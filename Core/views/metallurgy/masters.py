"""Views for metallurgy ticket management."""

import json
import logging
import math
import re
import traceback
from datetime import datetime
from decimal import Decimal, InvalidOperation
from uuid import uuid4

from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import HttpResponseBadRequest, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from Accounts.models import Employee
from Core.tasks import send_metallurgy_ticket_created_mail
from Core.trigger import (get_menu_mail_recipients,
                          queue_metallurgy_notification)
from Core.utils.createLog import CreateLog

from ...models.extra import AssetLogs
from ...models.metallurgy import (InhouseMaster, MetallurgyInstrument,
                                  MetallurgyNotification, MetallurgyReport,
                                  MetallurgyTicket, MetallurgyUserMaster,
                                  ProcessMaster, ScaleMaster, Specpartmaster,
                                  VendorMaster)
from ...views.metallurgy.met_extras import (approval_users_qs_for_ticket,
                                            build_filter,
                                            can_manage_metallurgy_tickets,
                                            employee_can_operate_metallurgy,
                                            employee_in_ticket_scope,
                                            employee_is_metallurgy_admin,
                                            get_scope)

logger = logging.getLogger(__name__)

DIVISION_WISE_PLANT_CODE = "123"
PART_EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9._%+-]+@lgb\.co\.in")
OPERATOR_REPORT_IMAGE_FIELDS = {
    "micro_photo_case": "micro_photo_case",
    "micro_photo_core": "micro_photo_core",
    "micro_photo_scale": "micro_other",
    "micro_photo_nmtp": "micro_nmtp",
}
PART_MEASUREMENT_GROUPS = {
    "pcd": "PCD",
    "rcd": "RCD",
    "id": "ID",
    "od": "OD",
}
DEFAULT_CUT_OFF_CONFIGURATION = [
    {"id": "surface-cut-off", "title": "Surface Cut Off", "value": ""},
    {"id": "core-cut-off", "title": "Core Cut Off", "value": ""},
]


def _parse_part_emails(raw_value):
    """Parse Tagify JSON or comma-separated part emails into a validated list."""
    raw_value = (raw_value or "").strip()
    if not raw_value:
        return []

    if raw_value.startswith("["):
        try:
            tags = json.loads(raw_value)
        except json.JSONDecodeError as exc:
            raise ValueError("The part email list is invalid.") from exc

        if not isinstance(tags, list):
            raise ValueError("The part email list is invalid.")

        values = []
        for tag in tags:
            value = tag.get("value") if isinstance(tag, dict) else tag
            if not isinstance(value, str):
                raise ValueError("The part email list is invalid.")
            values.append(value.strip())
    else:
        values = [value.strip() for value in re.split(r"[,;\r\n]+", raw_value)]

    emails = [value for value in values if value]
    if any(not PART_EMAIL_PATTERN.fullmatch(email) for email in emails):
        raise ValueError("Only valid email addresses ending in @lgb.co.in are allowed.")

    return emails


def _measurement_input_text(value):
    if value is None or isinstance(value, bool):
        return ""
    if isinstance(value, (str, int, float)):
        return str(value)
    return ""


def _default_cut_off_configuration():
    return json.loads(json.dumps(DEFAULT_CUT_OFF_CONFIGURATION))


def _cut_off_configuration_for_ui(dimensional_specs, legacy_cut_off=None):
    if isinstance(dimensional_specs, dict):
        saved_configuration = dimensional_specs.get("cut_off_configuration")
        if isinstance(saved_configuration, list):
            configuration = []
            used_ids = set()
            for index, row in enumerate(saved_configuration, start=1):
                if not isinstance(row, dict):
                    continue
                cut_off_id = _measurement_input_text(row.get("id")).strip()
                if (
                    not re.fullmatch(r"[a-zA-Z0-9_-]{1,100}", cut_off_id)
                    or cut_off_id in used_ids
                ):
                    cut_off_id = f"cut-off-{index}"
                    while cut_off_id in used_ids:
                        cut_off_id += "-1"
                used_ids.add(cut_off_id)
                title = _measurement_input_text(row.get("title")).strip()
                configuration.append(
                    {
                        "id": cut_off_id,
                        "title": title or f"Cut Off {index}",
                        "value": _measurement_input_text(row.get("value")),
                    }
                )
            return configuration

    legacy_value = _measurement_input_text(legacy_cut_off)
    if legacy_value:
        return [{"id": "legacy-cut-off", "title": "Cut Off", "value": legacy_value}]
    return _default_cut_off_configuration()


def _parse_cut_off_configuration(raw_value):
    try:
        submitted = json.loads(raw_value or "[]")
    except (TypeError, json.JSONDecodeError):
        return None, [], "The Cut Off configuration is invalid."
    if not isinstance(submitted, list):
        return None, [], "The Cut Off configuration is invalid."

    configuration = []
    input_configuration = []
    seen_ids = set()
    for index, row in enumerate(submitted, start=1):
        if not isinstance(row, dict):
            return None, input_configuration, f"Cut Off entry {index} is invalid."
        cut_off_id = _measurement_input_text(row.get("id")).strip()
        title = _measurement_input_text(row.get("title")).strip()
        raw_value = row.get("value")
        valid_id = bool(re.fullmatch(r"[a-zA-Z0-9_-]{1,100}", cut_off_id))
        input_entry = {
            "id": cut_off_id if valid_id else f"cut-off-{index}",
            "title": title,
            "value": _measurement_input_text(raw_value),
        }
        input_configuration.append(input_entry)
        if not valid_id:
            return (
                None,
                input_configuration,
                f"Cut Off entry {index} has an invalid ID.",
            )
        if cut_off_id in seen_ids:
            return None, input_configuration, "Cut Off entry IDs must be unique."
        if not title:
            return None, input_configuration, f"Cut Off entry {index} needs a title."
        if raw_value is not None and (
            isinstance(raw_value, bool) or not isinstance(raw_value, (str, int, float))
        ):
            return (
                None,
                input_configuration,
                f"Cut Off entry '{title}' has an invalid value.",
            )
        value = input_entry["value"]
        if index == 1 and len(value) > 100:
            return (
                None,
                input_configuration,
                "The first Cut Off value must be 100 characters or fewer.",
            )
        configuration.append(input_entry)
        seen_ids.add(cut_off_id)
    return configuration, input_configuration, None


def _default_measurement_group_titles():
    return PART_MEASUREMENT_GROUPS.copy()


def _measurement_group_titles_from_specs(dimensional_specs):
    titles = _default_measurement_group_titles()
    if not isinstance(dimensional_specs, dict):
        return titles

    saved_titles = dimensional_specs.get("group_titles")
    if not isinstance(saved_titles, dict):
        return titles

    for group in PART_MEASUREMENT_GROUPS:
        title = _measurement_input_text(saved_titles.get(group)).strip()
        if title:
            titles[group] = title
    return titles


def _default_measurement_configuration(fixed_values=None):
    fixed_values = fixed_values or {}
    categories = []
    for group, label in PART_MEASUREMENT_GROUPS.items():
        categories.append(
            {
                "id": group,
                "title": label,
                "min_fields": [
                    {
                        "id": f"{group}-min-default",
                        "label": f"{label} Min",
                        "value": _measurement_input_text(
                            fixed_values.get(f"{group}_min")
                        ),
                    }
                ],
                "max_fields": [
                    {
                        "id": f"{group}-max-default",
                        "label": f"{label} Max",
                        "value": _measurement_input_text(
                            fixed_values.get(f"{group}_max")
                        ),
                    }
                ],
            }
        )
    return {"schema_version": 2, "categories": categories}


def _measurement_configuration_for_ui(dimensional_specs, fixed_values=None):
    if not isinstance(dimensional_specs, dict):
        dimensional_specs = {}

    saved_configuration = dimensional_specs.get("measurement_configuration")
    if isinstance(saved_configuration, dict):
        configuration, _, error = _parse_measurement_configuration(
            json.dumps(saved_configuration)
        )
        if not error:
            for category in configuration["categories"]:
                if category["id"] in PART_MEASUREMENT_GROUPS:
                    group = category["id"]
                    category["min_fields"][0]["value"] = _measurement_input_text(
                        (fixed_values or {}).get(f"{group}_min")
                    )
                    category["max_fields"][0]["value"] = _measurement_input_text(
                        (fixed_values or {}).get(f"{group}_max")
                    )
            return configuration

    configuration = _default_measurement_configuration(fixed_values)
    legacy_titles = _measurement_group_titles_from_specs(dimensional_specs)
    categories_by_id = {
        category["id"]: category for category in configuration["categories"]
    }
    for group, category in categories_by_id.items():
        category["title"] = legacy_titles[group]

    for index, row in enumerate(_custom_measurements_from_specs(dimensional_specs)):
        category = categories_by_id.get(row["group"])
        if category is None:
            continue
        title = row["title"].strip()
        if not title:
            continue
        category["min_fields"].append(
            {
                "id": f"legacy-{row['group']}-{index}-min",
                "label": f"{title} Min",
                "value": row["min"],
            }
        )
        category["max_fields"].append(
            {
                "id": f"legacy-{row['group']}-{index}-max",
                "label": f"{title} Max",
                "value": row["max"],
            }
        )
    return configuration


def _part_measurements_for_list(part, configuration):
    measurements = []
    for key, title, minimum, maximum in (
        (
            "fixed:surface",
            "Surface",
            getattr(part, "surface_min", None),
            getattr(part, "surface_max", None),
        ),
        (
            "fixed:core",
            "Core",
            getattr(part, "core_min", None),
            getattr(part, "core_max", None),
        ),
        (
            "fixed:ecd",
            "ECD",
            getattr(part, "ecd_min", None),
            getattr(part, "ecd_max", None),
        ),
    ):
        measurements.append(
            {
                "key": key,
                "title": title,
                "min_fields": [
                    {
                        "label": "Min",
                        "value": _measurement_input_text(minimum) or "-",
                    }
                ],
                "max_fields": [
                    {
                        "label": "Max",
                        "value": _measurement_input_text(maximum) or "-",
                    }
                ],
            }
        )

    for category in configuration["categories"]:
        fields_by_side = {
            side: [
                {
                    "label": field["label"],
                    "value": _measurement_input_text(field.get("value")) or "-",
                }
                for field in category[f"{side}_fields"]
            ]
            for side in ("min", "max")
        }
        measurements.append(
            {
                "key": f"configured:{category['title'].casefold()}",
                "title": category["title"],
                "min_fields": fields_by_side["min"],
                "max_fields": fields_by_side["max"],
            }
        )
    return measurements


def _parse_measurement_configuration(raw_value):
    """Validate the editable category and independent measurement-field data."""
    try:
        submitted = json.loads(raw_value or "{}")
    except (TypeError, json.JSONDecodeError):
        return None, {}, "The measurement configuration is invalid."
    if not isinstance(submitted, dict) or not isinstance(
        submitted.get("categories"), list
    ):
        return (
            None,
            submitted if isinstance(submitted, dict) else {},
            ("The measurement configuration is invalid."),
        )

    input_configuration = submitted
    categories = []
    seen_category_ids = set()
    seen_category_titles = set()
    seen_field_ids = set()
    fixed_category_ids = set(PART_MEASUREMENT_GROUPS)
    number_pattern = r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"

    for index, category in enumerate(submitted["categories"], start=1):
        if not isinstance(category, dict):
            return (
                None,
                input_configuration,
                f"Measurement category {index} is invalid.",
            )
        category_id = _measurement_input_text(category.get("id")).strip()
        title = _measurement_input_text(category.get("title")).strip()
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,100}", category_id):
            return (
                None,
                input_configuration,
                f"Measurement category {index} has an invalid ID.",
            )
        if category_id in seen_category_ids:
            return None, input_configuration, "Measurement category IDs must be unique."
        seen_category_ids.add(category_id)
        if not title:
            return None, input_configuration, "Category titles cannot be empty."
        normalized_title = title.casefold()
        if normalized_title in seen_category_titles:
            return (
                None,
                input_configuration,
                f"Category title '{title}' is already used.",
            )
        seen_category_titles.add(normalized_title)

        if category_id in PART_MEASUREMENT_GROUPS:
            fixed_category_ids.discard(category_id)
        elif not category_id.startswith("custom-"):
            return (
                None,
                input_configuration,
                f"Measurement category '{title}' has an invalid ID.",
            )

        parsed_category = {
            "id": category_id,
            "title": title,
            "min_fields": [],
            "max_fields": [],
        }
        for side in ("min", "max"):
            raw_fields = category.get(f"{side}_fields")
            if not isinstance(raw_fields, list) or not raw_fields:
                return (
                    None,
                    input_configuration,
                    f"Category '{title}' must have at least one {side.upper()} field.",
                )
            for field_index, field in enumerate(raw_fields, start=1):
                if not isinstance(field, dict):
                    return (
                        None,
                        input_configuration,
                        f"Category '{title}' has an invalid {side.upper()} field.",
                    )
                field_id = _measurement_input_text(field.get("id")).strip()
                label = _measurement_input_text(field.get("label")).strip()
                raw_value = field.get("value")
                if raw_value is not None and (
                    isinstance(raw_value, bool)
                    or not isinstance(raw_value, (str, int, float))
                ):
                    return (
                        None,
                        input_configuration,
                        (f"'{label or side.upper()}' must be a valid number."),
                    )
                raw_number = _measurement_input_text(field.get("value")).strip()
                if not re.fullmatch(r"[a-zA-Z0-9_-]{1,100}", field_id):
                    return (
                        None,
                        input_configuration,
                        (
                            f"Category '{title}' has a {side.upper()} field with an invalid ID."
                        ),
                    )
                if field_id in seen_field_ids:
                    return (
                        None,
                        input_configuration,
                        "Measurement field IDs must be unique.",
                    )
                seen_field_ids.add(field_id)
                if not label:
                    return (
                        None,
                        input_configuration,
                        f"Category '{title}' {side.upper()} field {field_index} needs a label.",
                    )

                value = None
                if raw_number:
                    if not re.fullmatch(number_pattern, raw_number):
                        return (
                            None,
                            input_configuration,
                            (f"'{label}' must be a valid number."),
                        )
                    try:
                        decimal_value = Decimal(raw_number)
                    except InvalidOperation:
                        return (
                            None,
                            input_configuration,
                            (f"'{label}' must be a valid number."),
                        )
                    try:
                        is_finite_float = math.isfinite(float(decimal_value))
                    except (OverflowError, ValueError):
                        is_finite_float = False
                    if not decimal_value.is_finite() or not is_finite_float:
                        return (
                            None,
                            input_configuration,
                            (f"'{label}' must be a finite number."),
                        )
                    value = float(decimal_value)

                parsed_category[f"{side}_fields"].append(
                    {"id": field_id, "label": label, "value": value}
                )
        categories.append(parsed_category)

    if fixed_category_ids:
        return (
            None,
            input_configuration,
            ("The PCD, RCD, ID and OD categories cannot be removed."),
        )

    configuration = {"schema_version": 2, "categories": categories}
    for category in categories:
        pair_count = max(
            len(category["min_fields"]),
            len(category["max_fields"]),
        )
        for field_index in range(pair_count):
            min_fields = category["min_fields"]
            max_fields = category["max_fields"]
            min_value = (
                min_fields[field_index]["value"]
                if field_index < len(min_fields)
                else None
            )
            max_value = (
                max_fields[field_index]["value"]
                if field_index < len(max_fields)
                else None
            )
            if (
                min_value is not None
                and max_value is not None
                and min_value > max_value
            ):
                return (
                    None,
                    input_configuration,
                    f"'{category['title']}' Min cannot be greater than Max.",
                )
    return configuration, input_configuration, None


def _measurement_configuration_for_storage(configuration):
    stored = json.loads(json.dumps(configuration))
    for category in stored["categories"]:
        if category["id"] in PART_MEASUREMENT_GROUPS:
            category["min_fields"][0].pop("value", None)
            category["max_fields"][0].pop("value", None)
    return stored


def _parse_measurement_group_titles(post_data):
    posted_values = {
        group: post_data.get(f"measurement_title_{group}")
        for group in PART_MEASUREMENT_GROUPS
    }
    if all(value is None for value in posted_values.values()):
        return None, None

    titles = {
        group: _measurement_input_text(value) for group, value in posted_values.items()
    }
    for group, label in PART_MEASUREMENT_GROUPS.items():
        if not titles[group].strip():
            return titles, f"{label} measurement title cannot be empty."
    return titles, None


def _validate_fixed_measurement_groups(post_data):
    number_pattern = r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"
    for group, label in PART_MEASUREMENT_GROUPS.items():
        bounds = []
        for bound_name in ("min", "max"):
            value = _measurement_input_text(
                post_data.get(f"{group}_{bound_name}")
            ).strip()
            if not value:
                bounds.append(None)
                continue
            if not re.fullmatch(number_pattern, value):
                return f"{label} {bound_name.title()} must be a valid number."
            try:
                bound = Decimal(value)
            except InvalidOperation:
                return f"{label} {bound_name.title()} must be a valid number."
            if not bound.is_finite() or not math.isfinite(float(bound)):
                return f"{label} {bound_name.title()} must be a valid number."
            bounds.append(bound)

        min_bound, max_bound = bounds
        if min_bound is not None and max_bound is not None and min_bound > max_bound:
            return f"{label} Min cannot be greater than {label} Max."
    return None


def _parse_dynamic_measurements(raw_value, group_titles=None):
    """Validate the submitted custom measurement rows."""
    group_titles = group_titles or _default_measurement_group_titles()
    try:
        submitted_rows = json.loads(raw_value or "[]")
    except (TypeError, json.JSONDecodeError):
        return None, [], "The additional measurements are invalid."

    if not isinstance(submitted_rows, list):
        return None, [], "The additional measurements are invalid."

    input_rows = []
    for row in submitted_rows:
        if not isinstance(row, dict):
            return None, input_rows, "The additional measurements are invalid."
        input_rows.append(
            {
                "group": _measurement_input_text(row.get("group")).strip().lower(),
                "title": _measurement_input_text(row.get("title")),
                "min": _measurement_input_text(row.get("min")),
                "max": _measurement_input_text(row.get("max")),
            }
        )

    measurements = []
    seen_titles = set()
    for group, default_title in _default_measurement_group_titles().items():
        base_title = _measurement_input_text(group_titles.get(group)).strip()
        seen_titles.add((group, (base_title or default_title).lower()))
    for index, row in enumerate(input_rows, start=1):
        group = row["group"].strip().lower()
        title = row["title"].strip()
        min_value = row["min"].strip()
        max_value = row["max"].strip()

        if not group and not title and not min_value and not max_value:
            continue
        if group not in PART_MEASUREMENT_GROUPS:
            return (
                None,
                [
                    submitted_row
                    for submitted_row in input_rows
                    if submitted_row["group"] in PART_MEASUREMENT_GROUPS
                ],
                f"Additional measurement {index} has an invalid group.",
            )
        if not title and not min_value and not max_value:
            continue
        if not title:
            return (
                None,
                input_rows,
                f"{PART_MEASUREMENT_GROUPS[group]} measurement {index} needs a title.",
            )

        normalized_title = (group, title.lower())
        if normalized_title in seen_titles:
            return (
                None,
                input_rows,
                f"'{title}' is already used in the {PART_MEASUREMENT_GROUPS[group]} group.",
            )
        seen_titles.add(normalized_title)

        bounds = []
        for bound_name, value in (("Min", min_value), ("Max", max_value)):
            if not value:
                bounds.append(None)
                continue
            if not re.fullmatch(
                r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?",
                value,
            ):
                return (
                    None,
                    input_rows,
                    f"Measurement {index} {bound_name} must be a valid number.",
                )
            try:
                bound = Decimal(value)
            except InvalidOperation:
                return (
                    None,
                    input_rows,
                    f"Measurement {index} {bound_name} must be a valid number.",
                )
            if not bound.is_finite() or not math.isfinite(float(bound)):
                return (
                    None,
                    input_rows,
                    f"Measurement {index} {bound_name} must be a finite number.",
                )
            bounds.append(bound)

        min_bound, max_bound = bounds
        if min_bound is not None and max_bound is not None and min_bound > max_bound:
            return (
                None,
                input_rows,
                f"Measurement '{title}' Min cannot be greater than Max.",
            )

        measurements.append(
            {
                "group": group,
                "title": title,
                "min": float(min_bound) if min_bound is not None else None,
                "max": float(max_bound) if max_bound is not None else None,
            }
        )

    return measurements, input_rows, None


def _custom_measurements_from_specs(dimensional_specs):
    if isinstance(dimensional_specs, dict):
        dimensional_specs = dimensional_specs.get("custom_measurements", [])
    if not isinstance(dimensional_specs, list):
        return []
    return [
        {
            "group": _measurement_input_text(item.get("group")).lower(),
            "title": _measurement_input_text(item.get("title")),
            "min": _measurement_input_text(item.get("min")),
            "max": _measurement_input_text(item.get("max")),
        }
        for item in dimensional_specs
        if isinstance(item, dict)
        and _measurement_input_text(item.get("group")).lower()
        in PART_MEASUREMENT_GROUPS
    ]


def _legacy_measurement_configuration(group_titles, measurements, fixed_values):
    configuration = _default_measurement_configuration(fixed_values)
    categories = {category["id"]: category for category in configuration["categories"]}
    group_titles = group_titles or _default_measurement_group_titles()
    for group, category in categories.items():
        category["title"] = (
            _measurement_input_text(group_titles.get(group)).strip()
            or PART_MEASUREMENT_GROUPS[group]
        )

    for index, row in enumerate(measurements, start=1):
        category = categories.get(row["group"])
        if category is None:
            continue
        title = row["title"].strip()
        category["min_fields"].append(
            {
                "id": f"legacy-{row['group']}-{index}-min",
                "label": f"{title} Min",
                "value": row["min"],
            }
        )
        category["max_fields"].append(
            {
                "id": f"legacy-{row['group']}-{index}-max",
                "label": f"{title} Max",
                "value": row["max"],
            }
        )
    return configuration


@login_required(login_url="signin")
def create_ticket(request):
    """Create a new metallurgy ticket if user is authorized."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        plant_obj, plant_code, division_obj = get_scope(request, employee, user_role)
        if not plant_obj:
            return redirect("select_plant")
        if plant_code == DIVISION_WISE_PLANT_CODE and not division_obj:
            messages.error(request, "Please select division.")
            return redirect("select_plant")
        plant_filter = build_filter(plant_obj, plant_code, division_obj)
        surface_scales = ScaleMaster.objects.filter(
            **plant_filter,
            scale_type="SURFACE",
            is_active=True,
        ).order_by("scale_name")

        core_scales = ScaleMaster.objects.filter(
            **plant_filter,
            scale_type="CORE",
            is_active=True,
        ).order_by("scale_name")

        ecd_scales = ScaleMaster.objects.filter(
            **plant_filter,
            scale_type="ECD",
            is_active=True,
        ).order_by("scale_name")
        if request.method == "POST":
            try:
                date = request.POST["date"]
                # Disable future dates (compare in local timezone, not UTC)
                if date > timezone.localdate().isoformat():
                    messages.error(request, "Future dates are not allowed.")
                    return render(
                        request,
                        "metallurgy/create_ticket.html",
                        {
                            "parts": Specpartmaster.objects.filter(**plant_filter),
                            "processes": ProcessMaster.objects.filter(**plant_filter),
                            "vendors": VendorMaster.objects.filter(**plant_filter),
                            "inhouse": InhouseMaster.objects.filter(**plant_filter),
                            "surface_scales": surface_scales,
                            "core_scales": core_scales,
                            "ecd_scales": ecd_scales,
                            "now": timezone.now(),
                        },
                    )
                shift = request.POST["shift"]
                received_from = (
                    request.POST.get("received_from", "").strip()
                    or request.POST.get("vendor", "").strip()
                    or "GEAR INWARD"
                )
                part_number = request.POST["part_number"]
                part_name = request.POST["part_name"]
                try:
                    sampling_qty = MetallurgyTicket._meta.get_field(
                        "sampling_qty"
                    ).clean(request.POST.get("sampling_qty"), None)
                except ValidationError:
                    return render(
                        request,
                        "metallurgy/create_ticket.html",
                        {
                            "sampling_qty_error": ("Enter a valid sampling quantity."),
                            "parts": Specpartmaster.objects.filter(**plant_filter),
                            "processes": ProcessMaster.objects.filter(**plant_filter),
                            "vendors": VendorMaster.objects.filter(**plant_filter),
                            "inhouse": InhouseMaster.objects.filter(**plant_filter),
                            "surface_scales": surface_scales,
                            "core_scales": core_scales,
                            "ecd_scales": ecd_scales,
                            "now": timezone.now(),
                        },
                    )
                process = request.POST.get("process")
                vendor_type = request.POST.get("vendor_type")
                vendor = request.POST.get("vendor", "").strip()
                if not vendor:
                    messages.error(request, "Please select Inhouse Loc or Vendor.")
                    return render(
                        request,
                        "metallurgy/create_ticket.html",
                        {
                            "parts": Specpartmaster.objects.filter(**plant_filter),
                            "processes": ProcessMaster.objects.filter(**plant_filter),
                            "vendors": VendorMaster.objects.filter(**plant_filter),
                            "inhouse": InhouseMaster.objects.filter(**plant_filter),
                            "surface_scales": surface_scales,
                            "core_scales": core_scales,
                            "ecd_scales": ecd_scales,
                            "now": timezone.now(),
                        },
                    )
                batch_number = request.POST.get("batch_number")
                batch_qty = request.POST.get("batch_qty")
                batch_scale = request.POST.get("batch_qty_scale")
                material_grade = request.POST.get("material_grade")
                customer_email = request.POST.get("customer_email")
                mail_id = request.POST.get("mail_id")
                spec_surface_min = request.POST.get("spec_surface_min")
                spec_surface_max = request.POST.get("spec_surface_max")
                spec_surface_scale = request.POST.get("spec_surface_scale")
                spec_core_min = request.POST.get("spec_core_min")
                spec_core_max = request.POST.get("spec_core_max")
                spec_core_scale = request.POST.get("spec_core_scale")
                spec_casedepth_min = request.POST.get("spec_casedepth_min")
                spec_casedepth_max = request.POST.get("spec_casedepth_max")
                spec_ecd_scale = request.POST.get("spec_ecd_scale")
                microcase_spec = request.POST.get("microcase_spec")
                microcore_spec = request.POST.get("microcore_spec")
                spec_gbo = request.POST.get("spec_gbo")
                spec_carbide = request.POST.get("spec_carbide")
                part_drawing = request.FILES.get("part_drawing")
                report_register_no = generate_report_no()
                reference_no = generate_reference_no()
                customer_name = request.POST.get("customer_name")
                customer_part_no = request.POST.get("customer_part_no")
                insepction_stage = request.POST.get("inspec_stage")
                selected_part = Specpartmaster.objects.filter(
                    part_no=part_number,
                    **plant_filter,
                ).first()

                if selected_part:
                    if not spec_surface_min:
                        spec_surface_min = selected_part.surface_min
                    if not spec_surface_max:
                        spec_surface_max = selected_part.surface_max
                    if not spec_core_min:
                        spec_core_min = selected_part.core_min
                    if not spec_core_max:
                        spec_core_max = selected_part.core_max
                    if not spec_casedepth_min:
                        spec_casedepth_min = selected_part.ecd_min
                    if not spec_casedepth_max:
                        spec_casedepth_max = selected_part.ecd_max
                    if not microcase_spec:
                        microcase_spec = selected_part.case_micro
                    if not microcore_spec:
                        microcore_spec = selected_part.core_micro
                    if not spec_gbo:
                        spec_gbo = selected_part.gbo
                    if not spec_carbide:
                        spec_carbide = selected_part.carbide
                    if not customer_name:
                        customer_name = selected_part.customer_name
                    if not customer_part_no:
                        customer_part_no = selected_part.customer_part_no
                    if not material_grade:
                        material_grade = selected_part.mat_grade
                    if selected_part.image:
                        part_drawing = selected_part.image

                data = {
                    "date": date,
                    "shift": shift,
                    "received_from": received_from,
                    "part_number": part_number,
                    "part_name": part_name,
                    "sampling_qty": sampling_qty,
                    "process": process,
                    "vendor_type": vendor_type,
                    "vendor_details": vendor,
                    "batch_number": batch_number,
                    "batch_qty": batch_qty,
                    "batch_qty_scale": batch_scale,
                    "material_grade": material_grade,
                    "customer_email": customer_email,
                    "mail_id": mail_id,
                    "report_register_no": report_register_no,
                    "reference_no": reference_no,
                    "spec_surface_scale": spec_surface_scale,
                    "spec_core_scale": spec_core_scale,
                    "spec_casedepth_scale": spec_ecd_scale,
                    "status": "created",
                }

                for k, v in data.items():
                    print(f"{k}: {v} ({len(str(v)) if v else 0})")
                ticket = MetallurgyTicket.objects.create(
                    plant=plant_obj,
                    division=division_obj,
                    date=date,
                    shift=shift,
                    received_from=received_from,
                    part_number=part_number,
                    part_name=part_name,
                    sampling_qty=sampling_qty,
                    process=process,
                    vendor_type=vendor_type,
                    vendor_details=vendor,
                    batch_number=batch_number,
                    batch_qty=batch_qty,
                    batch_qty_scale=batch_scale,
                    material_grade=material_grade,
                    customer_email=customer_email,
                    mail_id=mail_id,
                    report_register_no=report_register_no,
                    reference_no=reference_no,
                    spec_surface_min=spec_surface_min,
                    spec_surface_max=spec_surface_max,
                    spec_surface_scale=spec_surface_scale,
                    spec_core_min=spec_core_min,
                    spec_core_max=spec_core_max,
                    spec_core_scale=spec_core_scale,
                    spec_casedepth_min=spec_casedepth_min,
                    spec_casedepth_max=spec_casedepth_max,
                    spec_casedepth_scale=spec_ecd_scale,
                    cut_off=request.POST.get("cut_off"),
                    case_micro_spec=microcase_spec,
                    ticket_created_by=request.user.get_full_name()
                    or request.user.username,
                    core_micro_spec=microcore_spec,
                    spec_gbo=spec_gbo,
                    spec_carbide=spec_carbide,
                    part_drawing=part_drawing,
                    customer_name=customer_name,
                    customer_part_no=customer_part_no,
                    inspection_stage=insepction_stage,
                    status="created",
                )
                spec_part = Specpartmaster.objects.filter(
                    part_no=part_number,
                    **plant_filter,
                ).first()
                try:
                    AssetLogs.log(
                        request, "0", f"created ticket {ticket.report_register_no}"
                    )
                except Exception:
                    logger.exception(
                        "Ticket %s was created, but its audit log could not be saved.",
                        ticket.report_register_no,
                    )
                try:
                    recipients = get_menu_mail_recipients(
                        plant=plant_obj,
                        menu_code="METALLURGY",
                        division=division_obj,
                    )
                    send_metallurgy_ticket_created_mail(
                        recipients["to"],
                        recipients["cc"],
                        recipients["bcc"],
                        {
                            "ticket": ticket,
                            "plant": plant_obj,
                            "division": division_obj,
                            "created_by": request.user.get_full_name()
                            or request.user.username,
                        },
                    )
                except Exception as mail_exc:
                    logger.exception(
                        "Ticket creation notification failed for %s.",
                        ticket.report_register_no,
                    )
                    try:
                        CreateLog(
                            request,
                            "2",
                            f"Mail send failed for ticket {ticket.report_register_no}: {str(mail_exc)}",
                        )
                    except Exception:
                        logger.exception(
                            "Could not save the notification failure log for ticket %s.",
                            ticket.report_register_no,
                        )
                return render(
                    request,
                    "metallurgy/create_ticket.html",
                    {
                        "ticket": ticket,
                        "ticket_success": {
                            "reference_no": ticket.reference_no,
                            "report_register_no": ticket.report_register_no,
                        },
                        "parts": Specpartmaster.objects.filter(**plant_filter),
                        "processes": ProcessMaster.objects.filter(**plant_filter),
                        "vendors": VendorMaster.objects.filter(**plant_filter),
                        "inhouse": InhouseMaster.objects.filter(**plant_filter),
                        "spec_part": spec_part,
                        "surface_scales": surface_scales,
                        "core_scales": core_scales,
                        "ecd_scales": ecd_scales,
                        "now": timezone.now(),
                    },
                )

            except Exception:
                error_details = traceback.format_exc()
                logger.exception("Failed to create a metallurgy ticket.")
                try:
                    CreateLog(request, "2", f"Failed to create ticket: {error_details}")
                except Exception:
                    logger.exception("Could not save the ticket creation failure log.")
                return render(
                    request,
                    "metallurgy/create_ticket.html",
                    {
                        "error": "Something Went Wrong..",
                        "parts": Specpartmaster.objects.filter(**plant_filter),
                        "processes": ProcessMaster.objects.filter(**plant_filter),
                        "vendors": VendorMaster.objects.filter(**plant_filter),
                        "inhouse": InhouseMaster.objects.filter(**plant_filter),
                        "surface_scales": surface_scales,
                        "core_scales": core_scales,
                        "ecd_scales": ecd_scales,
                        "now": timezone.now(),
                    },
                )

        return render(
            request,
            "metallurgy/create_ticket.html",
            {
                "parts": Specpartmaster.objects.filter(**plant_filter),
                "processes": ProcessMaster.objects.filter(**plant_filter),
                "vendors": VendorMaster.objects.filter(**plant_filter),
                "inhouse": InhouseMaster.objects.filter(**plant_filter),
                "surface_scales": surface_scales,
                "core_scales": core_scales,
                "ecd_scales": ecd_scales,
                "now": timezone.now(),
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


def generate_report_no():
    """Generate the next report register number in the format IRYYYY-XXX."""
    current_year = datetime.now().year
    prefix = f"IR{current_year}"

    # Filter tickets for the current year
    last_ticket = (
        MetallurgyTicket.objects.filter(report_register_no__startswith=prefix)
        .order_by("id")
        .last()
    )

    if not last_ticket:
        next_seq = 1
    else:
        last_no = last_ticket.report_register_no.split("-")[-1]
        next_seq = int(last_no) + 1

    return f"{prefix}-{str(next_seq).zfill(3)}"


def generate_reference_no():
    """Generate the next unique reference number for metallurgy ticket."""
    last_ticket = MetallurgyTicket.objects.order_by("-id").first()
    if not last_ticket or not last_ticket.reference_no:
        return "LGBmtgref001"
    try:
        last_number = int(last_ticket.reference_no.replace("LGBmtgref", ""))
    except ValueError:
        last_number = 0
    new_number = last_number + 1
    return f"LGBmtgref{new_number:03d}"


@login_required(login_url="signin")
def edit_ticket(request, ticket_id):
    """Allow editing of a metallurgy ticket."""
    employee = (
        Employee.objects.filter(employee_code=request.user)
        .select_related("role")
        .first()
    )
    if not can_manage_metallurgy_tickets(employee):
        return HttpResponseForbidden("You are not allowed to edit metallurgy tickets.")

    ticket = get_object_or_404(MetallurgyTicket, pk=ticket_id)
    if request.method == "POST":
        form_errors = []

        for field_name, model_field, label in (
            ("received_from", "received_from", "Received From"),
            ("part_number", "part_number", "Part Number"),
            ("part_name", "part_name", "Part Name"),
            ("vendor", "vendor_details", "Vendor"),
        ):
            value = request.POST.get(field_name, getattr(ticket, model_field))
            if not value or not value.strip():
                form_errors.append(f"{label} is required.")

        shift = request.POST.get("shift", ticket.shift)
        if shift not in {"I", "II", "III"}:
            form_errors.append("Select a valid shift.")

        def clean_ticket_field(field_name, value, label):
            try:
                return MetallurgyTicket._meta.get_field(field_name).clean(value, ticket)
            except ValidationError:
                form_errors.append(f"Enter a valid {label}.")
                return None

        date_value = request.POST.get("date", ticket.date)
        cleaned_date = clean_ticket_field("date", date_value, "date")
        sampling_qty_value = request.POST.get("sampling_qty", ticket.sampling_qty)
        cleaned_sampling_qty = clean_ticket_field(
            "sampling_qty", sampling_qty_value, "sampling quantity"
        )

        batch_qty_value = request.POST.get("batch_qty", "")
        cleaned_batch_qty = ticket.batch_qty
        if batch_qty_value:
            cleaned_batch_qty = clean_ticket_field(
                "batch_qty", batch_qty_value, "batch quantity"
            )

        if form_errors:
            return render(
                request,
                "metallurgy/edit_ticket.html",
                {"ticket": ticket, "form_errors": form_errors},
            )

        try:
            ticket.part_number = request.POST.get("part_number", ticket.part_number)
            ticket.part_name = request.POST.get("part_name", ticket.part_name)
            ticket.sampling_qty = cleaned_sampling_qty
            ticket.reference_no = request.POST.get("iom_ref_no") or ticket.reference_no
            ticket.process = request.POST.get("process", ticket.process)
            ticket.vendor_details = request.POST.get("vendor", ticket.vendor_details)
            ticket.batch_number = request.POST.get("batch_number", ticket.batch_number)
            ticket.batch_qty = cleaned_batch_qty
            ticket.received_from = request.POST.get(
                "received_from", ticket.received_from
            )
            ticket.shift = shift
            ticket.date = cleaned_date
            ticket.save()
            CreateLog(request, "1", f"Edited metallurgy ticket {ticket_id}")
            messages.success(request, "Metallurgy ticket updated successfully.")
            return redirect("metallurgy_all_tickets")
        except Exception as e:
            CreateLog(
                request,
                "2",
                f"Failed to edit metallurgy ticket {ticket_id}: {str(e)}",
            )
            raise
    return render(request, "metallurgy/edit_ticket.html", {"ticket": ticket})


def view_ticket(request, report_register_no):
    """View the ticket and its related reports."""
    ticket = get_object_or_404(MetallurgyTicket, report_register_no=report_register_no)
    results = MetallurgyReport.objects.filter(ticket=ticket)
    return render(
        request, "metallurgy/view_ticket.html", {"ticket": ticket, "results": results}
    )


@login_required(login_url="signin")
def fill_metallurgy_form(request, report_register_no):
    """Handle filling out the metallurgy form for authorized users."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    is_admin = employee_is_metallurgy_admin(employee)
    if is_admin or employee_can_operate_metallurgy(employee):

        ticket = get_object_or_404(
            MetallurgyTicket, report_register_no=report_register_no.strip()
        )
        if not employee_in_ticket_scope(
            request, employee, ticket, allow_unassigned_division=True
        ):
            return HttpResponseForbidden(
                "This ticket is outside your plant or division."
            )
        if MetallurgyReport.objects.filter(ticket=ticket).exists():
            return redirect(
                "view_metallurgy_report",
                report_register_no=ticket.report_register_no,
            )

        if request.method == "POST":
            cut_off_value_field = MetallurgyReport._meta.get_field("cut_off_value")
            raw_cut_off_value = request.POST.get("cut_off_value")
            if raw_cut_off_value is None or not raw_cut_off_value.strip():
                cut_off_value = cut_off_value_field.to_python(
                    cut_off_value_field.get_default()
                )
            else:
                try:
                    cut_off_value = cut_off_value_field.clean(
                        raw_cut_off_value.strip(),
                        None,
                    )
                except ValidationError:
                    return HttpResponseBadRequest(
                        "Cut Off Value must be a valid decimal value."
                    )

            try:
                submission_event_id = str(uuid4())
                _, plant_code, division_obj = get_scope(request, employee, user_role)
                if (
                    not is_admin
                    and plant_code == DIVISION_WISE_PLANT_CODE
                    and division_obj
                    and ticket.division_id is None
                ):
                    ticket.division = division_obj
                    ticket.save(update_fields=["division"])

                observation_json = request.POST.get("observation_table", "").strip()
                parsed_observation = {}
                if observation_json:
                    try:
                        parsed_observation = json.loads(observation_json)
                    except json.JSONDecodeError:
                        parsed_observation = {}
                if isinstance(parsed_observation, dict):
                    parsed_observation.pop("_workflow", None)

                case_depths = [
                    "0.05",
                    "0.10",
                    "0.20",
                    "0.30",
                    "0.40",
                    "0.50",
                    "0.60",
                    "0.70",
                ]
                submitted_at = timezone.now()
                observation_table = {
                    "depth_values": [],
                    "case_micro": request.POST.get("obs_case_micro", ""),
                    "core_micro": request.POST.get("obs_core_micro", ""),
                    "gbo": request.POST.get("obs_gbo", ""),
                    "carbide": request.POST.get("obs_carbide", ""),
                    "_workflow": {
                        "status": "SUBMITTED",
                        "history": [
                            {
                                "event": "ticket_created",
                                "at": (
                                    ticket.ticket_created_at.isoformat()
                                    if ticket.ticket_created_at
                                    else submitted_at.isoformat()
                                ),
                                "by": ticket.ticket_created_by or "System",
                                "username": "",
                                "previous_status": "",
                                "new_status": "CREATED",
                                "details": (
                                    f"Ticket {ticket.report_register_no} created."
                                ),
                            },
                            {
                                "event": "submitted",
                                "event_id": submission_event_id,
                                "at": submitted_at.isoformat(),
                                "by": employee.employee_name,
                                "username": request.user.username,
                                "previous_status": "CREATED",
                                "new_status": "SUBMITTED",
                                "admin_action": is_admin,
                            },
                        ],
                    },
                }
                if parsed_observation:
                    observation_table.update(parsed_observation)
                    summary_data = parsed_observation.get("summary", {})
                    observation_table["case_micro"] = summary_data.get(
                        "case_micro",
                        observation_table.get("case_micro", ""),
                    )
                    observation_table["core_micro"] = summary_data.get(
                        "core_micro",
                        observation_table.get("core_micro", ""),
                    )
                    observation_table["gbo"] = summary_data.get(
                        "gbo",
                        observation_table.get("gbo", ""),
                    )
                    observation_table["carbide"] = summary_data.get(
                        "carbide",
                        observation_table.get("carbide", ""),
                    )

                specification = {
                    "spec_surface_scale": request.POST.get("spec_surface_scale", ""),
                    "spec_core_scale": request.POST.get("spec_core_scale", ""),
                    "spec_casedepth_scale": request.POST.get(
                        "spec_casedepth_scale", ""
                    ),
                    "case_micro_spec": request.POST.get("case_micro_spec", ""),
                    "core_micro_spec": request.POST.get("core_micro_spec", ""),
                    "spec_gbo": request.POST.get("spec_gbo", ""),
                    "spec_carbide": request.POST.get("spec_carbide", ""),
                }

                def safe_split(value):
                    try:
                        parts = [p.strip() for p in str(value).split("-")]
                        return (parts[0], parts[1]) if len(parts) == 2 else ("", "")
                    except Exception:
                        return "", ""

                ticket.spec_surface_min, ticket.spec_surface_max = safe_split(
                    specification["spec_surface_scale"]
                )
                ticket.spec_core_min, ticket.spec_core_max = safe_split(
                    specification["spec_core_scale"]
                )
                ticket.spec_casedepth_min, ticket.spec_casedepth_max = safe_split(
                    specification["spec_casedepth_scale"]
                )

                ticket.case_micro_spec = specification["case_micro_spec"]
                ticket.core_micro_spec = specification["core_micro_spec"]
                ticket.spec_gbo = specification["spec_gbo"]
                ticket.spec_carbide = specification["spec_carbide"]
                ticket.save()

                if not observation_table.get("depth_values"):
                    for idx, depth in enumerate(case_depths, start=1):
                        observation_table["depth_values"].append(
                            {
                                "depth": depth,
                                "pcd": request.POST.get(
                                    f"pcd_{depth.replace('.', '')}", ""
                                ),
                                "surface": request.POST.get(f"s{idx}", ""),
                                "core": request.POST.get(f"r{idx}", ""),
                            }
                        )
                    for key, value in request.POST.items():
                        if key.startswith("pcd_") and key not in [
                            f"pcd_{depth.replace('.', '')}" for depth in case_depths
                        ]:
                            depth = key.replace("pcd_", "").replace("_", ".")
                            sample_index = key.replace("pcd_", "")

                            observation_table["depth_values"].append(
                                {
                                    "depth": depth,
                                    "pcd": value,
                                    "surface": request.POST.get(f"s{sample_index}", ""),
                                    "core": request.POST.get(f"r{sample_index}", ""),
                                }
                            )

                observation_table["depth_values"] = sorted(
                    observation_table.get("depth_values", []),
                    key=lambda x: float(x.get("depth", 0)),
                )
                defaults = {
                    "plant": ticket.plant,
                    "division": ticket.division,
                    "surface_hardness": request.POST.get("obs_surface", ""),
                    "core_hardness": request.POST.get("obs_core", ""),
                    "effective_case_depth": request.POST.get("obs_depth", ""),
                    "observation_table": observation_table,
                    "case_micro": request.POST.get("case_micro", ""),
                    "core_micro": request.POST.get("core_micro", ""),
                    "gbo": observation_table.get("gbo", ""),
                    "cut_off_value": cut_off_value,
                    "remarks": request.POST.get("remarks", ""),
                    "disposition": request.POST.get("disposition", ""),
                    "checked_by": request.user.get_full_name() or request.user.username,
                    "verified_by": request.POST.get("verified_by", ""),
                    "approved_by": request.POST.get("approved_by", ""),
                    "instruments_used": request.POST.getlist("instruments_used"),
                    "micro_case_magnification": request.POST.get(
                        "micro_case_magnification", ""
                    ),
                    "micro_core_magnification": request.POST.get(
                        "micro_core_magnification", ""
                    ),
                    "micro_gbo_magnification": request.POST.get(
                        "micro_gbo_magnification", ""
                    ),
                    "micro_carbide_magnification": request.POST.get(
                        "micro_carbide_magnification", ""
                    ),
                    "submitted_by": (
                        request.user.username
                        if request.user.is_authenticated
                        else "Operator"
                    ),
                }
                defaults.update(
                    {
                        model_field: request.FILES[upload_field]
                        for upload_field, model_field in OPERATOR_REPORT_IMAGE_FIELDS.items()
                        if upload_field in request.FILES
                    }
                )

                report, _ = MetallurgyReport.objects.update_or_create(
                    ticket=ticket,
                    defaults=defaults,
                )

                # Update ticket status
                ticket.inspected_by = (
                    request.user.get_full_name() or request.user.username
                )
                ticket.status = "solved"
                ticket.save(update_fields=["inspected_by", "status"])

                transaction.on_commit(
                    lambda: queue_metallurgy_notification(
                        report,
                        submission_event_id,
                        MetallurgyNotification.TYPE_SUBMISSION_PDF,
                        request=request,
                    ),
                    robust=True,
                )

                messages.success(
                    request,
                    f"Report {ticket.report_register_no} submitted successfully.",
                )
                return redirect("solve_metallurgy_ticket")
            except Exception:
                error_details = traceback.format_exc()
                logger.exception(
                    "Failed to save metallurgy report %s.",
                    ticket.report_register_no,
                )
                AssetLogs.log(
                    request,
                    "2",
                    (
                        f"Error saving metallurgy report "
                        f"{ticket.report_register_no}: {error_details}"
                    ),
                )
                CreateLog(
                    request,
                    "2",
                    (
                        f"Error saving metallurgy report "
                        f"{ticket.report_register_no}: {error_details}"
                    ),
                )
                return HttpResponseBadRequest(
                    f"Unable to save report {ticket.report_register_no}. "
                    "Please contact support with this report number."
                )
        # Get current scope
        part_drawing_available = bool(
            ticket.part_drawing
            and ticket.part_drawing.storage.exists(ticket.part_drawing.name)
        )
        if is_admin:
            instrument_filter = {"plant": ticket.plant}
            if ticket.division_id:
                instrument_filter["division"] = ticket.division
        else:
            plant_obj, plant_code, division_obj = get_scope(
                request, employee, user_role
            )
            instrument_filter = {"plant": plant_obj}
            if plant_code == DIVISION_WISE_PLANT_CODE:
                instrument_filter["division"] = division_obj

        instrument_choices = MetallurgyInstrument.objects.filter(
            **instrument_filter
        ).order_by("instrument_id")
        return render(
            request,
            "metallurgy_operator/metallurgy_operator.html",
            {
                "ticket": ticket,
                "part_drawing_available": part_drawing_available,
                "show_gbo_carbide": bool(
                    (ticket.spec_gbo and str(ticket.spec_gbo).strip())
                    or (ticket.spec_carbide and str(ticket.spec_carbide).strip())
                ),
                "today": timezone.now(),
                "approval_users": approval_users_qs_for_ticket(ticket),
                "instrument_choices": instrument_choices,
            },
        )

    return HttpResponseForbidden(
        "Only Metallurgy Operators or Admins can submit reports."
    )


def part_master_page(request):
    """View and manage the part master list for authorized users."""

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    if user_role in ["1", "2", "3a", "3b", "4a", "4b", "4c", "5a", "5b", "6"]:
        plant_obj, plant_code, division_obj = get_scope(request, employee, user_role)
        if not plant_obj:
            return redirect("select_plant")
        if plant_code == DIVISION_WISE_PLANT_CODE and not division_obj:
            messages.error(request, "Please select division.")
            return redirect("select_plant")
        master_filter = build_filter(plant_obj, plant_code, division_obj)
        surface_scales = ScaleMaster.objects.filter(
            **master_filter,
            scale_type="SURFACE",
            is_active=True,
        ).order_by("scale_name")

        core_scales = ScaleMaster.objects.filter(
            **master_filter,
            scale_type="CORE",
            is_active=True,
        ).order_by("scale_name")

        ecd_scales = ScaleMaster.objects.filter(
            **master_filter,
            scale_type="ECD",
            is_active=True,
        ).order_by("scale_name")

        def render_part_master(
            dynamic_measurements_json=None,
            group_titles=None,
            part_form_values=None,
            cut_off_configuration_json=None,
        ):
            parts = Specpartmaster.objects.filter(**master_filter).order_by("-id")
            measurement_columns = [
                {"key": "fixed:surface", "title": "Surface"},
                {"key": "fixed:core", "title": "Core"},
                {"key": "fixed:ecd", "title": "ECD"},
            ]
            measurement_column_keys = {column["key"] for column in measurement_columns}
            has_parts = False
            for part in parts:
                has_parts = True
                part_image = getattr(part, "image", None)
                part.image_available = bool(
                    part_image
                    and getattr(part_image, "name", "")
                    and part_image.storage.exists(part_image.name)
                )
                measurement_configuration = _measurement_configuration_for_ui(
                    part.dimensional_specs,
                    {
                        f"{group}_{bound}": getattr(part, f"{group}_{bound}", None)
                        for group in PART_MEASUREMENT_GROUPS
                        for bound in ("min", "max")
                    },
                )
                cut_off_configuration = _cut_off_configuration_for_ui(
                    part.dimensional_specs,
                    getattr(part, "cut_off", None),
                )
                part.dimensional_specs_json = json.dumps(
                    {
                        **measurement_configuration,
                        "cut_off_configuration": cut_off_configuration,
                    }
                )
                part.cut_off_configuration_json = json.dumps(cut_off_configuration)
                part.measurement_categories_for_list = _part_measurements_for_list(
                    part, measurement_configuration
                )
                for category in part.measurement_categories_for_list:
                    if category["key"] not in measurement_column_keys:
                        measurement_columns.append(
                            {
                                "key": category["key"],
                                "title": category["title"],
                            }
                        )
                        measurement_column_keys.add(category["key"])

            if not has_parts:
                for category in _default_measurement_configuration()["categories"]:
                    key = f"configured:{category['title'].casefold()}"
                    if key not in measurement_column_keys:
                        measurement_columns.append(
                            {"key": key, "title": category["title"]}
                        )
                        measurement_column_keys.add(key)

            for part in parts:
                measurements_by_key = {
                    category["key"]: category
                    for category in part.measurement_categories_for_list
                }
                part.measurement_list_columns = [
                    measurements_by_key.get(
                        column["key"],
                        {
                            "title": column["title"],
                            "min_fields": [],
                            "max_fields": [],
                        },
                    )
                    for column in measurement_columns
                ]

            group_titles = group_titles or _default_measurement_group_titles()
            if dynamic_measurements_json is None:
                dynamic_measurements_json = json.dumps(
                    _default_measurement_configuration()
                )
            if cut_off_configuration_json is None:
                cut_off_configuration_json = json.dumps(
                    _default_cut_off_configuration()
                )
            return render(
                request,
                "metallurgy/spec_partno_master.html",
                {
                    "parts": parts,
                    "surface_scales": surface_scales,
                    "core_scales": core_scales,
                    "ecd_scales": ecd_scales,
                    "measurement_columns": measurement_columns,
                    "measurement_groups": [
                        (
                            group,
                            label,
                            group_titles[group],
                            (part_form_values or {}).get(f"{group}_min", ""),
                            (part_form_values or {}).get(f"{group}_max", ""),
                        )
                        for group, label in PART_MEASUREMENT_GROUPS.items()
                    ],
                    "dynamic_measurements_json": dynamic_measurements_json,
                    "cut_off_configuration_json": cut_off_configuration_json,
                    "part_form_values": part_form_values or {},
                },
            )

        def render_form_error(
            message,
            input_rows,
            group_titles=None,
            part_form_values=None,
            cut_off_configuration_json=None,
        ):
            messages.error(request, message)
            return render_part_master(
                json.dumps(input_rows),
                group_titles,
                part_form_values,
                cut_off_configuration_json,
            )

        if request.method == "POST":
            part_id = request.POST.get("part_id")
            raw_cut_off_configuration = request.POST.get("cut_off_configuration")
            if raw_cut_off_configuration is None:
                cut_off_configuration = None
                input_cut_off_configuration = None
                cut_off_error = None
            else:
                (
                    cut_off_configuration,
                    input_cut_off_configuration,
                    cut_off_error,
                ) = _parse_cut_off_configuration(raw_cut_off_configuration)
            if input_cut_off_configuration is None:
                cut_off_configuration_json = json.dumps(
                    _cut_off_configuration_for_ui(
                        {},
                        request.POST.get("cut_off"),
                    )
                )
            else:
                cut_off_configuration_json = json.dumps(input_cut_off_configuration)
            part_no = request.POST.get("part_no", "").strip()
            part_name = request.POST.get("part_name", "").strip()
            customer_name = request.POST.get("customer_name", "").strip()
            customer_part_no = request.POST.get("customer_part_no", "").strip()
            material_grade = request.POST.get("mat_grade", "").strip()
            image = request.FILES.get("image")
            group_titles, group_title_error = _parse_measurement_group_titles(
                request.POST
            )
            raw_dynamic_measurements = request.POST.get("dynamic_measurements")
            if raw_dynamic_measurements is None and part_id:
                dynamic_measurements = None
                input_configuration = {}
                dynamic_error = None
            elif raw_dynamic_measurements is None:
                (
                    dynamic_measurements,
                    input_configuration,
                    dynamic_error,
                ) = _parse_measurement_configuration(
                    json.dumps(_default_measurement_configuration(request.POST))
                )
            else:
                try:
                    submitted_measurements = json.loads(
                        raw_dynamic_measurements or "{}"
                    )
                except (TypeError, json.JSONDecodeError):
                    submitted_measurements = None
                if isinstance(submitted_measurements, dict):
                    (
                        dynamic_measurements,
                        input_configuration,
                        dynamic_error,
                    ) = _parse_measurement_configuration(raw_dynamic_measurements)
                elif isinstance(submitted_measurements, list):
                    legacy_measurements, input_configuration, dynamic_error = (
                        _parse_dynamic_measurements(
                            raw_dynamic_measurements,
                            group_titles,
                        )
                    )
                    dynamic_measurements = None
                    if dynamic_error is None:
                        legacy_configuration = _legacy_measurement_configuration(
                            group_titles,
                            legacy_measurements,
                            request.POST,
                        )
                        (
                            dynamic_measurements,
                            input_configuration,
                            dynamic_error,
                        ) = _parse_measurement_configuration(
                            json.dumps(legacy_configuration)
                        )
                else:
                    dynamic_measurements = None
                    input_configuration = {}
                    dynamic_error = "The measurement configuration is invalid."
            if group_title_error:
                return render_form_error(
                    group_title_error,
                    input_configuration,
                    group_titles,
                    request.POST,
                    cut_off_configuration_json,
                )
            if dynamic_error:
                return render_form_error(
                    dynamic_error,
                    input_configuration,
                    group_titles,
                    request.POST,
                    cut_off_configuration_json,
                )
            fixed_measurement_error = _validate_fixed_measurement_groups(request.POST)
            if fixed_measurement_error:
                return render_form_error(
                    fixed_measurement_error,
                    input_configuration,
                    group_titles,
                    request.POST,
                    cut_off_configuration_json,
                )
            if cut_off_error:
                return render_form_error(
                    cut_off_error,
                    input_configuration,
                    group_titles,
                    request.POST,
                    cut_off_configuration_json,
                )

            # 🔹 Basic validation
            if not part_no or not part_name:
                messages.error(request, "Part No and Part Name are required!")
                return redirect("part_master_page")

            # 🔹 Duplicate check (UPDATED ✅)
            existing_qs = Specpartmaster.objects.filter(
                **master_filter,
                part_no__iexact=part_no,
                customer_part_no__iexact=customer_part_no,
            )

            if part_id:
                existing_qs = existing_qs.exclude(id=part_id)

            if existing_qs.exists():
                messages.error(
                    request,
                    f"Part '{part_no}' with Customer Part '{customer_part_no}' already exists!",
                )
                return redirect("part_master_page")

            # 🔹 Create / Update
            if part_id:
                part = get_object_or_404(Specpartmaster, id=part_id, **master_filter)
                action = "updated"
            else:
                part = Specpartmaster(plant=plant_obj, division=division_obj)
                action = "created"

            raw_part_emails = request.POST.get("part_emails")
            if raw_part_emails is None and part_id:
                raw_part_emails = json.dumps(part.part_emails or [])
            try:
                part_emails = _parse_part_emails(raw_part_emails or "")
            except ValueError as exc:
                messages.error(request, str(exc))
                return redirect("part_master_page")
            if not part_emails:
                messages.error(request, "Email is required.")
                return redirect("part_master_page")
            if request.POST.get("part_emails") is not None:
                part.part_emails = part_emails

            # 🔹 Assign fields
            part.part_no = part_no
            part.part_name = part_name
            part.customer_name = customer_name or None
            part.customer_part_no = customer_part_no or None
            part.division = division_obj
            part.surface_min = request.POST.get("surface_min") or None
            part.surface_max = request.POST.get("surface_max") or None
            part.core_min = request.POST.get("core_min") or None
            part.core_max = request.POST.get("core_max") or None
            part.ecd_min = request.POST.get("ecd_min") or None
            part.ecd_max = request.POST.get("ecd_max") or None
            for group in PART_MEASUREMENT_GROUPS:
                for bound in ("min", "max"):
                    value = request.POST.get(f"{group}_{bound}")
                    if value is None and dynamic_measurements is not None:
                        category = next(
                            category
                            for category in dynamic_measurements["categories"]
                            if category["id"] == group
                        )
                        value = category[f"{bound}_fields"][0]["value"]
                    setattr(
                        part,
                        f"{group}_{bound}",
                        value if value is not None and value != "" else None,
                    )
            part.surface_scale = request.POST.get("surface_scale")
            part.core_scale = request.POST.get("core_scale")
            part.ecd_scale = request.POST.get("ecd_scale")
            if cut_off_configuration is not None:
                part.cut_off = (
                    cut_off_configuration[0]["value"] if cut_off_configuration else None
                )
            elif request.POST.get("cut_off") is not None:
                part.cut_off = request.POST.get("cut_off")
            part.case_micro = request.POST.get("case_micro")
            part.core_micro = request.POST.get("core_micro")
            part.gbo = request.POST.get("gbo")
            part.carbide = request.POST.get("carbide")
            part.mat_grade = material_grade or None
            if dynamic_measurements is not None or cut_off_configuration is not None:
                dimensional_specs = getattr(part, "dimensional_specs", {})
                if not isinstance(dimensional_specs, dict):
                    dimensional_specs = {}
                dimensional_specs = dimensional_specs.copy()
                if dynamic_measurements is not None:
                    dimensional_specs.pop("group_titles", None)
                    dimensional_specs.pop("custom_measurements", None)
                    dimensional_specs["measurement_configuration"] = (
                        _measurement_configuration_for_storage(dynamic_measurements)
                    )
                if cut_off_configuration is not None:
                    dimensional_specs["cut_off_configuration"] = cut_off_configuration
                part.dimensional_specs = dimensional_specs
            if image:
                part.image = image
            try:
                part.save()
            except IntegrityError:
                messages.error(
                    request,
                    "Duplicate entry detected. Please check Part No + Customer Part No.",
                )
                return redirect("part_master_page")

            messages.success(
                request, f"Part '{part.part_no}' has been {action} successfully!"
            )
            return redirect("part_master_page")

        # 🔹 List
        return render_part_master()

    AssetLogs.log(request, "2", "Unauthorized access to part_master_page")
    logout(request)
    return redirect("signin")


def delete_part_master(request, spec_id):
    """Delete a part from the master list."""
    part = Specpartmaster.objects.get(id=spec_id)
    part_no = part.part_no
    part.delete()
    messages.success(request, f"Part {part_no} has been deleted successfully!")
    return redirect("part_master_page")


def process_master_page(request):
    """View and manage the process master list for authorized users."""

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        plant_obj, plant_code, division_obj = get_scope(request, employee, user_role)
        if not plant_obj:
            return redirect("select_plant")
        if plant_code == DIVISION_WISE_PLANT_CODE and not division_obj:
            messages.error(request, "Please select division.")
            return redirect("select_plant")
        plant_filter = build_filter(plant_obj, plant_code, division_obj)

        if request.method == "POST":
            process_id = request.POST.get("process_id")
            process_name = request.POST.get("process_name", "").strip()

            if not process_name:
                messages.error(request, "Process name is required!")
                return redirect("process_master_page")

            # 🔹 Duplicate check
            existing_qs = ProcessMaster.objects.filter(
                **plant_filter,
                process_name__iexact=process_name,
            )

            if process_id:
                existing_qs = existing_qs.exclude(id=process_id)

            if existing_qs.exists():
                messages.error(
                    request, f"Process '{process_name}' already exists for this plant!"
                )
                return redirect("process_master_page")

            if process_id:
                process = get_object_or_404(
                    ProcessMaster,
                    id=process_id,
                    **plant_filter,
                )
                process.process_name = process_name
                process.division = division_obj
                process.save()
                messages.success(request, "Process updated successfully!")

            else:
                try:
                    ProcessMaster.objects.create(
                        plant=plant_obj,
                        process_name=process_name,
                        division=division_obj,
                    )
                    messages.success(request, "Process created successfully!")
                except IntegrityError:
                    messages.error(request, "Process already exists for this plant!")

            return redirect("process_master_page")

        # 🔹 List
        processes = ProcessMaster.objects.filter(**plant_filter).order_by("-id")

        return render(
            request,
            "metallurgy/process_master.html",
            {"processes": processes},
        )

    # 🔹 Unauthorized
    AssetLogs.log(request, "2", "Unauthorized access to process_master_page")
    logout(request)
    return redirect("signin")


@login_required(login_url="signin")
def delete_process_master(request, process_id):
    """Delete a process within the user's plant/division scope (POST only)."""
    if request.method != "POST":
        messages.error(request, "Delete must use a confirmed form action.")
        return redirect("process_master_page")

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    if user_role not in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        AssetLogs.log(request, "2", "Unauthorized access to delete_process_master")
        logout(request)
        return redirect("signin")

    plant_obj, plant_code, division_obj = get_scope(request, employee, user_role)
    if not plant_obj:
        return redirect("select_plant")
    if plant_code == DIVISION_WISE_PLANT_CODE and not division_obj:
        messages.error(request, "Please select division.")
        return redirect("select_plant")
    plant_filter = build_filter(plant_obj, plant_code, division_obj)

    process = ProcessMaster.objects.filter(id=process_id, **plant_filter).first()
    if not process:
        messages.error(
            request,
            "Process not found, already deleted, or not in your current plant/division scope.",
        )
        return redirect("process_master_page")

    process_name = process.process_name
    process.delete()
    messages.success(request, f"Process {process_name} has been deleted successfully!")
    return redirect("process_master_page")


def vendor_master_page(request):
    """View and manage the vendor master list for authorized users."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        plant_obj, plant_code, division_obj = get_scope(request, employee, user_role)
        if not plant_obj:
            return redirect("select_plant")
        if plant_code == DIVISION_WISE_PLANT_CODE and not division_obj:
            messages.error(request, "Please select division.")
            return redirect("select_plant")
        plant_filter = build_filter(plant_obj, plant_code, division_obj)

        if request.method == "POST":
            vendor_id = request.POST.get("vendor_id")
            vendor_name = request.POST.get("vendor_name")

            if vendor_id:
                vendor = get_object_or_404(VendorMaster, id=vendor_id, **plant_filter)
                vendor.vendor_name = vendor_name
                vendor.division = division_obj
                vendor.save()
                messages.success(request, "Vendor updated successfully!")
            else:
                try:
                    VendorMaster.objects.create(
                        plant=plant_obj,
                        division=division_obj,
                        vendor_name=vendor_name,
                    )
                    messages.success(request, "Vendor created successfully!")
                except IntegrityError:
                    messages.error(request, "Vendor already exists for this plant!")
            return redirect("vendor_master_page")

        vendors = VendorMaster.objects.filter(**plant_filter).order_by("-id")
        return render(request, "metallurgy/vendor_master.html", {"vendors": vendors})

    AssetLogs.log(request, "2", "Unauthorized access to vendor_master_page")
    logout(request)
    return redirect("signin")


def delete_vendor_master(request, vendor_id):
    """Delete a vendor from the master list."""
    vendor = VendorMaster.objects.get(id=vendor_id)
    vendor_name = vendor.vendor_name
    vendor.delete()
    messages.success(request, f"Vendor {vendor_name} has been deleted successfully!")
    return redirect("vendor_master_page")


def inhouse_master_page(request):
    """View and manage the in-house master list for authorized users."""

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        plant_obj, plant_code, division_obj = get_scope(request, employee, user_role)
        if not plant_obj:
            return redirect("select_plant")
        if plant_code == DIVISION_WISE_PLANT_CODE and not division_obj:
            messages.error(request, "Please select division.")
            return redirect("select_plant")
        plant_filter = build_filter(plant_obj, plant_code, division_obj)

        # 🔹 Create / Update logic
        if request.method == "POST":
            inhouse_id = request.POST.get("inhouse_id")
            inhouse_name = request.POST.get("inhouse_name")

            if inhouse_id:
                # Update
                inhouse = get_object_or_404(
                    InhouseMaster, id=inhouse_id, **plant_filter
                )
                inhouse.inhouse_name = inhouse_name
                inhouse.division = division_obj
                inhouse.save()
                messages.success(request, "In-house location updated successfully!")
            else:
                # Create
                try:
                    InhouseMaster.objects.create(
                        plant=plant_obj,
                        inhouse_name=inhouse_name,
                        division=division_obj,
                    )
                    messages.success(request, "In-house location created successfully!")
                except IntegrityError:
                    messages.error(
                        request,
                        "In-house location already exists for this plant!",
                    )

            return redirect("inhouse_master_page")

        # 🔹 Fetch list
        inhouses = InhouseMaster.objects.filter(**plant_filter).order_by("-id")

        return render(
            request,
            "metallurgy/inhouse_master.html",
            {"inhouses": inhouses},
        )

    # 🔹 Unauthorized access
    AssetLogs.log(request, "2", "Unauthorized access to inhouse_master_page")
    logout(request)
    return redirect("signin")


def delete_inhouse_master(request, inhouse_id):
    """Delete an in-house location from the master list."""
    inhouse = InhouseMaster.objects.get(id=inhouse_id)
    inhouse_name = inhouse.inhouse_name
    inhouse.delete()
    messages.success(
        request, f"In-house location {inhouse_name} has been deleted successfully!"
    )
    return redirect("inhouse_master_page")


def user_master_page(request):
    """View and manage metallurgy approval user master records."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        plant_obj, plant_code, division_obj = get_scope(request, employee, user_role)
        if not plant_obj:
            return redirect("select_plant")
        if plant_code == DIVISION_WISE_PLANT_CODE and not division_obj:
            messages.error(request, "Please select division.")
            return redirect("select_plant")
        plant_filter = build_filter(plant_obj, plant_code, division_obj)

        if request.method == "POST":
            user_id = request.POST.get("user_id")
            employee_no = request.POST.get("employee_no", "").strip().upper()
            employee_name = request.POST.get("employee_name", "").strip().upper()
            is_active = request.POST.get("is_active") == "on"

            if not employee_no or not employee_name:
                messages.error(request, "Employee No and Employee Name are required!")
                return redirect("metallurgy_user_master_page")

            existing_qs = MetallurgyUserMaster.objects.filter(
                **plant_filter,
                employee_no__iexact=employee_no,
            )
            if user_id:
                existing_qs = existing_qs.exclude(id=user_id)
            if existing_qs.exists():
                messages.error(
                    request,
                    f"Employee No '{employee_no}' already exists for this plant!",
                )
                return redirect("metallurgy_user_master_page")

            if user_id:
                user_master = get_object_or_404(
                    MetallurgyUserMaster, id=user_id, **plant_filter
                )
                user_master.employee_no = employee_no
                user_master.employee_name = employee_name
                user_master.is_active = is_active
                user_master.division = division_obj

                user_master.save()
                messages.success(request, "Approval user updated successfully!")
            else:
                MetallurgyUserMaster.objects.create(
                    plant=plant_obj,
                    division=division_obj,
                    employee_no=employee_no,
                    employee_name=employee_name,
                    is_active=is_active,
                )
                messages.success(request, "Approval user created successfully!")

            return redirect("metallurgy_user_master_page")

        approval_users = MetallurgyUserMaster.objects.filter(**plant_filter).order_by(
            "-created_at"
        )
        edit_user = None
        edit_id = request.GET.get("edit")
        if edit_id:
            edit_user = get_object_or_404(
                MetallurgyUserMaster, id=edit_id, **plant_filter
            )
        return render(
            request,
            "metallurgy/user_master.html",
            {"approval_users": approval_users, "edit_user": edit_user},
        )

    AssetLogs.log(request, "2", "Unauthorized access to user_master_page")
    logout(request)
    return redirect("signin")


def delete_user_master(request, user_id):
    """Delete a metallurgy approval user from master list."""
    user_master = MetallurgyUserMaster.objects.get(id=user_id)
    emp_display = f"{user_master.employee_no} - {user_master.employee_name}"
    user_master.delete()
    messages.success(request, f"Approval user {emp_display} deleted successfully!")
    return redirect("metallurgy_user_master_page")
