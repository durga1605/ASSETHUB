"""Django views for metallurgy ticket and report management."""

import json
import logging
import re
from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponseBadRequest, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods
from openpyxl.cell.cell import MergedCell

from Accounts.models import Employee
from Core.trigger import (
    notify_metallurgy_report_rejected,
    notify_metallurgy_report_resubmitted,
    queue_metallurgy_notification,
)
from Core.utils.createLog import CreateLog

from ...models.extra import AssetLogs, PlantReportPrefix
from ...models.metallurgy import (
    MetallurgyInstrument,
    MetallurgyNotification,
    MetallurgyReport,
    MetallurgyTicket,
    Specpartmaster,
)
from .masters import approval_users_qs_for_ticket
from .met_extras import (
    REPORT_WORKFLOW_KEY,
    REPORT_WORKFLOW_STATUSES,
    build_filter,
    build_filter_from_ticket,
    can_manage_metallurgy_tickets,
    employee_can_approve_metallurgy,
    employee_can_operate_metallurgy,
    employee_can_correct_report,
    employee_can_verify_metallurgy,
    employee_in_ticket_scope,
    employee_is_metallurgy_admin,
    get_report_workflow,
    get_scope,
    record_report_workflow_event,
)

REPORT_IMAGE_FIELDS = (
    "micro_photo_case",
    "micro_photo_core",
    "micro_other",
    "micro_nmtp",
)
logger = logging.getLogger(__name__)
REPORT_IMAGE_DELETE_PREFIX = "delete_report_image_"


def _requested_report_image_deletions(post_data):
    expected_delete_keys = {
        f"{REPORT_IMAGE_DELETE_PREFIX}{field_name}"
        for field_name in REPORT_IMAGE_FIELDS
    }
    submitted_delete_keys = {
        key
        for key in post_data.keys()
        if key.startswith(REPORT_IMAGE_DELETE_PREFIX)
    }
    if submitted_delete_keys - expected_delete_keys:
        return None

    requested_deletions = []
    for field_name in REPORT_IMAGE_FIELDS:
        values = post_data.getlist(
            f"{REPORT_IMAGE_DELETE_PREFIX}{field_name}"
        )
        if len(values) > 1 or (values and values[0] not in ("", "1")):
            return None
        if values and values[0] == "1":
            requested_deletions.append(field_name)
    return requested_deletions


def _log_missing_report_image_deletion_flags(post_data, report_register_no):
    expected_delete_keys = {
        f"{REPORT_IMAGE_DELETE_PREFIX}{field_name}"
        for field_name in REPORT_IMAGE_FIELDS
    }
    missing_keys = expected_delete_keys - set(post_data.keys())
    if missing_keys:
        logger.warning(
            "Report update is missing image deletion flags for report %s fields %s.",
            report_register_no,
            sorted(missing_keys),
        )


def _sync_specpartmaster(ticket, ticket_update_fields):
    """Best-effort sync of editable specs back to Specpartmaster."""
    if not ticket_update_fields:
        return

    master_filter = build_filter_from_ticket(ticket)
    if not master_filter:
        return

    part_master = Specpartmaster.objects.filter(
        **master_filter,
        part_no__iexact=ticket.part_number,
    ).first()
    if not part_master and ticket.customer_part_no:
        part_master = Specpartmaster.objects.filter(
            **master_filter,
            customer_part_no__iexact=ticket.customer_part_no,
        ).first()
    if not part_master:
        return

    master_changed = False
    if (
        "case_micro_spec" in ticket_update_fields
        and part_master.case_micro != ticket.case_micro_spec
    ):
        part_master.case_micro = ticket.case_micro_spec
        master_changed = True
    if (
        "core_micro_spec" in ticket_update_fields
        and part_master.core_micro != ticket.core_micro_spec
    ):
        part_master.core_micro = ticket.core_micro_spec
        master_changed = True
    if "spec_gbo" in ticket_update_fields and part_master.gbo != ticket.spec_gbo:
        part_master.gbo = ticket.spec_gbo
        master_changed = True
    if (
        "spec_carbide" in ticket_update_fields
        and part_master.carbide != ticket.spec_carbide
    ):
        part_master.carbide = ticket.spec_carbide
        master_changed = True

    surface_min = _safe_master_float(ticket.spec_surface_min)
    surface_max = _safe_master_float(ticket.spec_surface_max)
    if "spec_surface_min" in ticket_update_fields and surface_min is not None:
        if part_master.surface_min != surface_min:
            part_master.surface_min = surface_min
            master_changed = True
    if "spec_surface_max" in ticket_update_fields and surface_max is not None:
        if part_master.surface_max != surface_max:
            part_master.surface_max = surface_max
            master_changed = True

    core_min = _safe_master_float(ticket.spec_core_min)
    core_max = _safe_master_float(ticket.spec_core_max)
    if "spec_core_min" in ticket_update_fields and core_min is not None:
        if part_master.core_min != core_min:
            part_master.core_min = core_min
            master_changed = True
    if "spec_core_max" in ticket_update_fields and core_max is not None:
        if part_master.core_max != core_max:
            part_master.core_max = core_max
            master_changed = True

    if master_changed:
        part_master.save()


def _depth_slug(depth_val):
    """Match operator input names: 0.05 -> pcd_005_1 style slug."""
    try:
        return f"{float(str(depth_val).strip()):.2f}".replace(".", "")
    except (ValueError, TypeError):
        return re.sub(r"[^\w]", "_", str(depth_val))


def _parse_hardness_spec(raw):
    """Parse combined hardness spec: '1.0-2.0', '>3.2', or single value."""
    text = (raw or "").strip()
    if not text:
        return "", ""
    if text.startswith(">"):
        return text, ""
    if "-" in text:
        min_val, max_val = text.split("-", 1)
        return min_val.strip(), max_val.strip()
    return text, ""


def _format_hardness_spec(min_val, max_val):
    """Build combined hardness spec for display / JSON storage."""
    min_text = "" if min_val is None else str(min_val).strip()
    max_text = "" if max_val is None else str(max_val).strip()
    if min_text.startswith(">"):
        return min_text
    if min_text and max_text:
        return f"{min_text}-{max_text}"
    return min_text or max_text


def _resolve_hardness_spec_display(obs_data, ticket, kind):
    """Prefer report JSON spec, then ticket min/max fields."""
    combined = str((obs_data or {}).get(f"spec_{kind}", "") or "").strip()
    if combined:
        return combined
    min_val = getattr(ticket, f"spec_{kind}_min", None)
    max_val = getattr(ticket, f"spec_{kind}_max", None)
    return _format_hardness_spec(min_val, max_val)


def _safe_master_float(value):
    """Convert ticket spec text to Specpartmaster FloatField when possible."""
    text = "" if value is None else str(value).strip()
    if not text or text.startswith(">"):
        return None
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def _effective_case_depth_as_map(obs_data, pcd_ids):
    """Normalize stored ECD to a dict keyed by pcd id string."""
    raw = obs_data.get("effective_case_depth") if obs_data else None
    pcd_ids = [str(p) for p in (pcd_ids or ["1"])]
    out = {pid: "" for pid in pcd_ids}
    if raw is None:
        return out
    if isinstance(raw, dict):
        for pid in pcd_ids:
            out[pid] = str(raw.get(pid, "") or "").strip()
        return out
    if pcd_ids:
        out[pcd_ids[0]] = str(raw).strip()
    return out


def _infer_pcd_ids_from_rows(depth_rows_raw):
    """Recover column ids from saved depth_values when pcd_ids missing."""
    for row in depth_rows_raw or []:
        pv = row.get("pcd_values") or {}
        if pv:
            try:
                return sorted([str(k) for k in pv.keys()], key=int)
            except ValueError:
                return sorted([str(k) for k in pv.keys()])
    return []


def _has_meaningful_row(row):
    """Return True when a depth row has any visible observation values."""
    if not row:
        return False
    depth = str(row.get("depth", "") or "").strip()
    surface = str(row.get("surface", "") or "").strip()
    core = str(row.get("core", "") or "").strip()
    for cell in row.get("pcd_cells") or []:
        if str(cell.get("value", "") or "").strip():
            return True
    for val in row.get("pcd_list") or []:
        if str(val or "").strip():
            return True
    pcd_values = row.get("pcd_values") or {}
    if any(str(val).strip() for val in pcd_values.values()):
        return True
    return bool(depth or surface or core)


def _ticket_master_fallback(ticket):
    """Return display-friendly ticket values using part master"""
    if not ticket or not ticket.part_number:
        return ticket

    master_filter = build_filter_from_ticket(ticket)
    if not master_filter:
        return ticket

    part_master = Specpartmaster.objects.filter(
        **master_filter,
        part_no__iexact=ticket.part_number,
    ).first()
    if not part_master and ticket.customer_part_no:
        part_master = Specpartmaster.objects.filter(
            **master_filter,
            customer_part_no__iexact=ticket.customer_part_no,
        ).first()

    if not part_master:
        return ticket

    def safe_val(value):
        return "" if value is None else str(value)

    ticket.part_name = ticket.part_name or part_master.part_name
    ticket.customer_name = ticket.customer_name or part_master.customer_name
    ticket.customer_part_no = ticket.customer_part_no or part_master.customer_part_no
    if not str(ticket.spec_surface_min or "").strip():
        ticket.spec_surface_min = safe_val(part_master.surface_min)
    if not str(ticket.spec_surface_max or "").strip():
        ticket.spec_surface_max = safe_val(part_master.surface_max)
    if not str(ticket.spec_core_min or "").strip():
        ticket.spec_core_min = safe_val(part_master.core_min)
    if not str(ticket.spec_core_max or "").strip():
        ticket.spec_core_max = safe_val(part_master.core_max)
    ticket.spec_casedepth_min = ticket.spec_casedepth_min or safe_val(
        part_master.ecd_min
    )
    ticket.spec_casedepth_max = ticket.spec_casedepth_max or safe_val(
        part_master.ecd_max
    )
    ticket.case_micro_spec = ticket.case_micro_spec or part_master.case_micro
    ticket.core_micro_spec = ticket.core_micro_spec or part_master.core_micro
    ticket.spec_gbo = ticket.spec_gbo or part_master.gbo
    ticket.spec_carbide = ticket.spec_carbide or part_master.carbide

    return ticket


def _resolve_excel_template_path():
    """Resolve Case Carburising template path from common locations."""
    filename = "Case Carburising With GBO (1).xlsx"
    base_dir = Path(getattr(settings, "BASE_DIR", Path.cwd()))
    candidates = [
        base_dir / filename,
        base_dir.parent / filename,
        base_dir / "Core" / "templates" / "metallurgy" / filename,
        base_dir / "Core" / "static" / "internal" / "excel" / filename,
    ]
    for path in candidates:
        if path.exists() and path.is_file():
            return path
    return None


def _resolve_logo_path(*names):
    """Resolve logo image path from common static folders."""
    base_dir = Path(getattr(settings, "BASE_DIR", Path.cwd()))
    for name in names:
        candidates = [
            base_dir / "Core" / "static" / "assets" / "img" / name,
            base_dir / "static" / "assets" / "img" / name,
        ]
        for path in candidates:
            if path.exists() and path.is_file():
                return path
    return None


def _all_cells(ws, max_rows=220, max_cols=24):
    """Yield a bounded set of worksheet cells for label matching."""
    for row in ws.iter_rows(min_row=1, max_row=max_rows, min_col=1, max_col=max_cols):
        yield from row


def _set_value_by_label_fragment(ws, label_fragment, value):
    """Set value for label patterns in same cell or adjacent cell."""
    target = value or "-"
    fragment = str(label_fragment).strip().lower()
    for cell in _all_cells(ws):
        text = str(cell.value or "").strip()
        if not text:
            continue
        if fragment in text.lower():
            if ":" in text:
                prefix, suffix = text.split(":", 1)
                # Pattern: "LABEL: value" in same cell.
                if str(suffix).strip():
                    cell.value = f"{prefix}: {target}"
                else:
                    # Pattern: "LABEL:" with value in neighbor merged cell.
                    if not _set_cell_value_safe(ws, cell.row, cell.column + 1, target):
                        cell.value = f"{prefix}: {target}"
            else:
                # Pattern: label text in one cell, value in next cell.
                if not _set_cell_value_safe(ws, cell.row, cell.column + 1, target):
                    cell.value = target
            return True
    return False


def _set_row_value_after_label(ws, row_label, value):
    """Set value in the next column for a row label."""
    target = value or "-"
    label = str(row_label).strip().lower()
    for cell in _all_cells(ws):
        text = str(cell.value or "").strip().lower()
        if text == label:
            ws.cell(row=cell.row, column=cell.column + 1).value = target
            return True
    return False


def _set_cell_value_safe(ws, row, col, value):
    """Set cell value safely even when target is part of merged range."""
    target = ws.cell(row=row, column=col)
    if not isinstance(target, MergedCell):
        target.value = value
        return True

    for merged in ws.merged_cells.ranges:
        if target.coordinate in merged:
            anchor = ws.cell(row=merged.min_row, column=merged.min_col)
            if not isinstance(anchor, MergedCell):
                anchor.value = value
                return True
            break
    return False


def _find_cell_by_fragment(ws, text_fragment, max_rows=260, max_cols=30):
    """Find first cell containing text fragment (case-insensitive)."""
    needle = str(text_fragment or "").strip().lower()
    if not needle:
        return None
    for cell in _all_cells(ws, max_rows=max_rows, max_cols=max_cols):
        txt = str(cell.value or "").strip().lower()
        if needle in txt:
            return cell
    return None


def _set_value_next_to_label(ws, label_fragment, value):
    """Set value in adjacent right cell when label cell found."""
    cell = _find_cell_by_fragment(ws, label_fragment)
    if not cell:
        return False
    target_val = value or "-"
    # Try next few columns to find writable target (merged-safe).
    for offset in range(1, 7):
        if _set_cell_value_safe(ws, cell.row, cell.column + offset, target_val):
            return True
    return False


def _hardness_row_maps(hardness_rows):
    """Build label/value maps from saved hardness_rows JSON (s1, r1, ...)."""
    surface_labels = {}
    surface_values = {}
    core_labels = {}
    core_values = {}
    if not isinstance(hardness_rows, dict):
        return surface_labels, surface_values, core_labels, core_values

    for entry in hardness_rows.get("surface", []) or []:
        if not isinstance(entry, dict):
            continue
        name = str(entry.get("name", "") or "")
        if not name.startswith("s"):
            continue
        label = str(entry.get("label", "") or "").strip()
        if label:
            surface_labels[name] = label
        surface_values[name] = str(entry.get("value", "") or "").strip()

    for entry in hardness_rows.get("core", []) or []:
        if not isinstance(entry, dict):
            continue
        name = str(entry.get("name", "") or "")
        if not name.startswith("r"):
            continue
        label = str(entry.get("label", "") or "").strip()
        if label:
            core_labels[name] = label
        core_values[name] = str(entry.get("value", "") or "").strip()

    return surface_labels, surface_values, core_labels, core_values


def _max_hardness_index(*maps):
    """Return highest numeric suffix among s1/r1 style keys."""
    max_idx = 0
    for mapping in maps:
        for key in mapping or {}:
            suffix = str(key)[1:]
            if suffix.isdigit():
                max_idx = max(max_idx, int(suffix))
    return max_idx


def _build_observation_context(report):
    """Shared GET context for observation table + dynamic PCD columns."""
    obs_data = report.observation_table or {}
    depth_rows_raw = obs_data.get("depth_values", [])
    pcd_ids = obs_data.get("pcd_ids") or []
    if not pcd_ids:
        pcd_ids = _infer_pcd_ids_from_rows(depth_rows_raw)
    if not pcd_ids:
        pcd_ids = ["1"]
    pcd_ids = [str(pid) for pid in pcd_ids]

    pcd_headers_map = obs_data.get("pcd_headers", {}) or {}
    pcd_headers = [
        pcd_headers_map.get(pid, f"PCD {idx + 1}") for idx, pid in enumerate(pcd_ids)
    ]
    primary_pcd_id = pcd_ids[0]

    master_spec_ecd = ""
    if report.ticket.spec_casedepth_min and report.ticket.spec_casedepth_max:
        master_spec_ecd = (
            f"{report.ticket.spec_casedepth_min}-{report.ticket.spec_casedepth_max}"
        )

    ecd_map = _effective_case_depth_as_map(obs_data, pcd_ids)

    spec_ecd_map = obs_data.get("spec_case_depth") or {}
    if isinstance(spec_ecd_map, str):
        spec_ecd_map = {}

    pcd_columns = []
    for idx, pid in enumerate(pcd_ids):
        label = pcd_headers_map.get(pid, f"PCD {idx + 1}")
        spec_row = str(spec_ecd_map.get(str(pid), "") or "").strip()
        if not spec_row:
            spec_row = master_spec_ecd
        pcd_columns.append(
            {
                "id": pid,
                "label": label,
                "ecd": ecd_map.get(pid, ""),
                "spec_ecd": spec_row,
            }
        )

    depth_rows = []

    hardness_rows = obs_data.get("hardness_rows") or {}
    (
        surface_label_map,
        surface_value_map,
        core_label_map,
        core_value_map,
    ) = _hardness_row_maps(hardness_rows)

    for idx, row in enumerate(depth_rows_raw):
        row_pcd_values = row.get("pcd_values", {})
        if not row_pcd_values:
            row_pcd_values = {pcd_ids[0]: row.get("pcd", "")}

        pcd_list = [row_pcd_values.get(pid, "") for pid in pcd_ids]
        pcd_cells = [
            {
                "id": pid,
                "value": row_pcd_values.get(pid, ""),
            }
            for pid in pcd_ids
        ]
        index_label = idx + 1
        surface_key = f"s{index_label}"
        core_key = f"r{index_label}"
        surface = surface_value_map.get(surface_key, "")
        if not surface:
            surface = str(row.get("surface", "") or "").strip()
        core = core_value_map.get(core_key, "")
        if not core:
            core = str(row.get("core", "") or "").strip()
        surface_label = (
            surface_label_map.get(surface_key, f"S{index_label}") if surface else ""
        )
        core_label = core_label_map.get(core_key, f"R{index_label}") if core else ""
        depth_rows.append(
            {
                "depth": row.get("depth", ""),
                "depth_slug": _depth_slug(row.get("depth", "")),
                "pcd_list": pcd_list,
                "pcd_cells": pcd_cells,
                "surface": surface,
                "core": core,
                "surface_label": surface_label,
                "core_label": core_label,
            }
        )

    max_hardness_idx = _max_hardness_index(
        surface_value_map, core_value_map, surface_label_map, core_label_map
    )
    if max_hardness_idx > len(depth_rows):
        for index_label in range(len(depth_rows) + 1, max_hardness_idx + 1):
            surface_key = f"s{index_label}"
            core_key = f"r{index_label}"
            depth_rows.append(
                {
                    "depth": "",
                    "depth_slug": "",
                    "pcd_list": ["" for _ in pcd_ids],
                    "pcd_cells": [{"id": pid, "value": ""} for pid in pcd_ids],
                    "surface": surface_value_map.get(surface_key, ""),
                    "core": core_value_map.get(core_key, ""),
                    "surface_label": surface_label_map.get(
                        surface_key, f"S{index_label}"
                    ),
                    "core_label": core_label_map.get(core_key, f"R{index_label}"),
                }
            )

    visible_depth_rows = [row for row in depth_rows if _has_meaningful_row(row)]
    depth_labels = [row.get("depth") for row in depth_rows]
    pcd_values = [row.get("pcd_list", [""])[0] for row in depth_rows]
    hardness_blank_rowspan = 0

    obs_table_split = False
    obs_depth_left = visible_depth_rows
    obs_depth_right = []

    return {
        "obs_data": obs_data,
        "depth_rows": depth_rows,
        "visible_depth_rows": visible_depth_rows,
        "obs_table_split": obs_table_split,
        "obs_depth_left": obs_depth_left,
        "obs_depth_right": obs_depth_right,
        "depth_labels": depth_labels,
        "pcd_values": pcd_values,
        "pcd_headers": pcd_headers,
        "pcd_ids": pcd_ids,
        "pcd_columns": pcd_columns,
        "primary_pcd_id": primary_pcd_id,
        "ecd_map": ecd_map,
        "spec_ecd_map": spec_ecd_map,
        "master_spec_ecd": master_spec_ecd,
        "hardness_blank_rowspan": hardness_blank_rowspan,
        "spec_surface_display": _resolve_hardness_spec_display(
            obs_data, report.ticket, "surface"
        ),
        "spec_core_display": _resolve_hardness_spec_display(
            obs_data, report.ticket, "core"
        ),
    }


def _get_adjacent_verification_reports(report):
    report_sequence = MetallurgyReport.objects.filter(
        ticket__plant=report.ticket.plant,
        ticket__division=report.ticket.division,
    )
    previous_position = Q(inspected_date__gt=report.inspected_date) | Q(
        inspected_date=report.inspected_date,
        pk__gt=report.pk,
    )
    next_position = Q(inspected_date__lt=report.inspected_date) | Q(
        inspected_date=report.inspected_date,
        pk__lt=report.pk,
    )

    previous_report = (
        report_sequence.filter(previous_position)
        .order_by("inspected_date", "pk")
        .values_list("ticket__report_register_no", flat=True)
        .first()
    )
    next_report = (
        report_sequence.filter(next_position)
        .order_by("-inspected_date", "-pk")
        .values_list("ticket__report_register_no", flat=True)
        .first()
    )
    return previous_report, next_report


def _build_report_image_attachments(report):
    attachments = {}
    for field_name in REPORT_IMAGE_FIELDS:
        image_file = getattr(report, field_name)
        if not image_file or not image_file.name:
            attachments[field_name] = None
            continue

        filename = Path(image_file.name).name
        url = (
            image_file.url
            if image_file.storage.exists(image_file.name)
            else None
        )
        attachments[field_name] = {"filename": filename, "url": url}
    return attachments


def _delete_stored_report_image(storage, name):
    try:
        if not storage.exists(name):
            logger.warning("Report image storage file is missing during cleanup.")
            return

        image_reference = Q(**{REPORT_IMAGE_FIELDS[0]: name})
        for field_name in REPORT_IMAGE_FIELDS[1:]:
            image_reference |= Q(**{field_name: name})

        if MetallurgyReport.objects.filter(image_reference).exists():
            logger.info("Retained report image because another report references it.")
            return

        storage.delete(name)
        logger.info("Deleted unreferenced report image from storage.")
    except Exception:
        logger.exception("Could not delete report image from configured storage.")


@login_required(login_url="signin")
@require_http_methods(["GET", "POST"])
def view_metallurgy_report(request, report_register_no):
    """View and update the metallurgy report for authorized users."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    is_admin = employee_is_metallurgy_admin(employee)

    if user_role in [
        "1",
        "2",
        "3a",
        "3b",
        "3c",
        "4a",
        "4b",
        "4c",
        "5a",
        "5b",
        "6",
    ] or is_admin:

        report = get_object_or_404(
            MetallurgyReport, ticket__report_register_no=report_register_no
        )
        ticket = report.ticket
        workflow = get_report_workflow(report)
        ticket_in_scope = employee_in_ticket_scope(request, employee, ticket)
        if not ticket_in_scope:
            return HttpResponseForbidden(
                "This report is outside your plant or division."
            )
        if not is_admin:
            if employee_can_operate_metallurgy(employee):
                if not employee_can_correct_report(employee, report):
                    return HttpResponseForbidden(
                        "Operators may access only their own reports."
                    )
            elif employee_can_verify_metallurgy(employee):
                if workflow["status"] not in {
                    "SUBMITTED",
                    "RESUBMITTED",
                    "VERIFIED",
                    "APPROVED",
                }:
                    return HttpResponseForbidden(
                        "This report is not available in the Verifier workflow."
                    )
            elif employee_can_approve_metallurgy(employee):
                if workflow["status"] not in {"VERIFIED", "APPROVED"}:
                    return HttpResponseForbidden(
                        "Only verifier-accepted reports are available to Approvers."
                    )
            else:
                return HttpResponseForbidden(
                    "You are not allowed to access this report."
                )

        if request.method == "POST":
            workflow_action = request.POST.get("workflow_action", "")

            if workflow_action == "admin_transition":
                if not is_admin:
                    return HttpResponseForbidden(
                        "Only an Admin may override report workflow."
                    )
                target_status = request.POST.get("target_status", "").strip().upper()
                reason = request.POST.get("override_reason", "").strip()
                if target_status not in REPORT_WORKFLOW_STATUSES:
                    return HttpResponseBadRequest("Invalid target workflow status.")
                if not reason:
                    return HttpResponseBadRequest(
                        "An override reason is required."
                    )

                overridden_at = timezone.now()
                actor_name = (
                    getattr(employee, "employee_name", "")
                    or getattr(request.user, "get_full_name", lambda: "")()
                    or request.user.username
                )
                with transaction.atomic():
                    report = MetallurgyReport.objects.select_for_update().get(
                        pk=report.pk
                    )
                    previous_status = get_report_workflow(report)["status"]
                    report.verified_by = (
                        actor_name
                        if target_status in {"VERIFIED", "APPROVED"}
                        and not report.verified_by
                        else report.verified_by
                    )
                    report.approved_by = (
                        actor_name
                        if target_status == "APPROVED"
                        else None
                    )
                    if target_status in {
                        "CREATED",
                        "SUBMITTED",
                        "REJECTED",
                        "RESUBMITTED",
                    }:
                        report.verified_by = None
                        report.approved_by = None
                    record_report_workflow_event(
                        report,
                        target_status,
                        {
                            "event": "admin_workflow_override",
                            "at": overridden_at.isoformat(),
                            "by": actor_name,
                            "username": request.user.username,
                            "reason": reason,
                            "previous_status": previous_status,
                            "new_status": target_status,
                            "admin_override": True,
                        },
                    )
                    report.save(
                        update_fields=[
                            "observation_table",
                            "verified_by",
                            "approved_by",
                        ]
                    )
                    ticket.verified_by = report.verified_by
                    ticket.approved_by = report.approved_by
                    ticket.save(update_fields=["verified_by", "approved_by"])

                messages.success(
                    request,
                    f"Workflow status changed to {target_status}.",
                )
                return redirect(
                    "view_metallurgy_report",
                    report_register_no=report_register_no,
                )

            if workflow_action == "reject":
                status = workflow["status"]
                can_verifier_reject = (
                    employee_can_verify_metallurgy(employee)
                    and status in {"SUBMITTED", "RESUBMITTED"}
                )
                can_approver_reject = (
                    employee_can_approve_metallurgy(employee)
                    and status == "VERIFIED"
                )
                if not (
                    is_admin
                    or can_verifier_reject
                    or can_approver_reject
                ) or not ticket_in_scope:
                    return HttpResponseForbidden(
                        "You are not allowed to reject this report."
                    )
                reason = request.POST.get("rejection_reason", "").strip()
                if not reason:
                    return HttpResponseBadRequest("A rejection reason is required.")

                with transaction.atomic():
                    report = MetallurgyReport.objects.select_for_update().get(
                        pk=report.pk
                    )
                    workflow = get_report_workflow(report)
                    can_verifier_reject = (
                        employee_can_verify_metallurgy(employee)
                        and workflow["status"] in {"SUBMITTED", "RESUBMITTED"}
                    )
                    can_approver_reject = (
                        employee_can_approve_metallurgy(employee)
                        and workflow["status"] == "VERIFIED"
                    )
                    if not (
                        is_admin
                        or can_verifier_reject
                        or can_approver_reject
                    ):
                        return HttpResponseBadRequest(
                            "This report is no longer available for rejection."
                        )

                    rejected_at = timezone.now()
                    rejection_event_id = str(uuid4())
                    actor_name = (
                        getattr(employee, "employee_name", "")
                        or getattr(request.user, "get_full_name", lambda: "")()
                        or request.user.username
                    )
                    current_status = workflow["status"]
                    record_report_workflow_event(
                        report,
                        "REJECTED",
                        {
                            "event": "rejected",
                            "event_id": rejection_event_id,
                            "at": rejected_at.isoformat(),
                            "by": actor_name,
                            "username": request.user.username,
                            "reason": reason,
                            "rejected_by_role": (
                                "admin"
                                if is_admin
                                else (
                                    "approver"
                                    if can_approver_reject
                                    else "verifier"
                                )
                            ),
                            "admin_override": bool(
                                is_admin
                                and current_status
                                not in {"SUBMITTED", "RESUBMITTED", "VERIFIED"}
                            ),
                            "photos": {
                                field_name: getattr(report, field_name).name
                                for field_name in REPORT_IMAGE_FIELDS
                            },
                        },
                    )
                    report.verified_by = None
                    report.approved_by = None
                    report.save(
                        update_fields=[
                            "observation_table",
                            "verified_by",
                            "approved_by",
                        ]
                    )
                    ticket.verified_by = None
                    ticket.approved_by = None
                    ticket.save(update_fields=["verified_by", "approved_by"])

                transaction.on_commit(
                    lambda: queue_metallurgy_notification(
                        report,
                        rejection_event_id,
                        MetallurgyNotification.TYPE_REJECTION,
                        request=request,
                    ),
                    robust=True,
                )
                messages.success(request, "Report returned to the operator.")
                return redirect(
                    "view_metallurgy_report", report_register_no=report_register_no
                )

            if workflow_action == "resubmit":
                if not is_admin and (
                    not employee_can_operate_metallurgy(employee)
                    or not employee_can_correct_report(employee, report)
                ):
                    return HttpResponseForbidden(
                        "Only the original operator may correct this report."
                    )
                if workflow["status"] != "REJECTED":
                    return HttpResponseBadRequest(
                        "This report is not awaiting correction."
                    )
            if workflow_action not in {"", "update", "resubmit"}:
                return HttpResponseBadRequest("Invalid report workflow action.")
            scope_valid = employee_in_ticket_scope(request, employee, ticket)
            if (
                not is_admin
                and employee_can_operate_metallurgy(employee)
                and employee_can_correct_report(employee, report)
                and workflow["status"] not in {"CREATED", "REJECTED"}
            ):
                return HttpResponseForbidden(
                    "This report is not open for editing."
                )
            can_edit_report = is_admin or (
                employee_can_operate_metallurgy(employee)
                and employee_can_correct_report(employee, report)
                and workflow["status"] in {"CREATED", "REJECTED"}
            )
            if not can_edit_report or not scope_valid:
                logger.warning(
                    "Denied report update for report %s: user=%s role=%s "
                    "workflow_status=%s scope_valid=%s.",
                    report_register_no,
                    request.user.username,
                    user_role,
                    workflow["status"],
                    scope_valid,
                )
                return HttpResponseForbidden(
                    "You are not allowed to modify this report."
                )
            if workflow_action == "resubmit" and workflow["status"] != "REJECTED":
                return HttpResponseForbidden(
                    "Only rejected reports can be resubmitted."
                )

            requested_image_deletions = _requested_report_image_deletions(
                request.POST
            )
            if requested_image_deletions is None:
                logger.warning(
                    "Rejected invalid report image deletion flags for report %s.",
                    report_register_no,
                )
                return HttpResponseBadRequest(
                    "Invalid report image deletion request."
                )

            if "verified_by" in request.POST or "approved_by" in request.POST:
                return HttpResponseBadRequest(
                    "Use the report workflow actions to verify or approve."
                )
            replacement_fields = set(request.FILES).intersection(
                requested_image_deletions
            )
            if replacement_fields:
                logger.info(
                    "Replacement upload takes precedence over deletion flag "
                    "for report %s fields %s.",
                    report_register_no,
                    sorted(replacement_fields),
                )
                requested_image_deletions = [
                    field_name
                    for field_name in requested_image_deletions
                    if field_name not in replacement_fields
                ]
            if requested_image_deletions:
                logger.info(
                    "Report image deletion requested for report %s fields %s.",
                    report_register_no,
                    requested_image_deletions,
                )

            existing_obs = report.observation_table or {}

            _log_missing_report_image_deletion_flags(
                request.POST,
                report_register_no,
            )
            image_files_to_delete = []
            deleted_photo_changes = []
            for field_name in requested_image_deletions:
                image_file = getattr(report, field_name)
                if not image_file or not image_file.name:
                    logger.warning(
                        "Rejected stale deletion flag for report %s field %s.",
                        report_register_no,
                        field_name,
                    )
                    return HttpResponseBadRequest(
                        "The selected report image is no longer attached."
                    )
                image_files_to_delete.append((image_file.storage, image_file.name))
                deleted_photo_changes.append(
                    {
                        "field": field_name,
                        "previous": image_file.name,
                        "previous_filename": Path(image_file.name).name,
                        "replacement": "",
                        "replacement_filename": "",
                        "removed": True,
                    }
                )
                setattr(report, field_name, None)

            # Full form submission — prefer full observation JSON (same as operator save)
            report.surface_hardness = request.POST.get("obs_surface", "").strip()
            report.core_hardness = request.POST.get("obs_core", "").strip()
            report.effective_case_depth = request.POST.get("obs_depth", "").strip()

            report.case_micro = request.POST.get("case_micro", "").strip()
            report.core_micro = request.POST.get("core_micro", "").strip()
            report.gbo = (
                request.POST.get("gbo_micro") or request.POST.get("gbo", "") or ""
            ).strip()
            carbide_obs = (
                request.POST.get("carbide_micro")
                or request.POST.get("obs_carbide")
                or ""
            ).strip()
            report.remarks = request.POST.get("remarks", "").strip()
            report.micro_case_magnification = request.POST.get(
                "micro_case_magnification", ""
            )

            report.micro_core_magnification = request.POST.get(
                "micro_core_magnification", ""
            )

            report.micro_gbo_magnification = request.POST.get(
                "micro_gbo_magnification", ""
            )

            report.micro_carbide_magnification = request.POST.get(
                "micro_carbide_magnification", ""
            )
            cov = request.POST.get("cut_off_value")
            if cov not in (None, ""):
                try:
                    report.cut_off_value = float(cov)
                except ValueError:
                    pass

            replacement_image_files = []
            # Uploaded images
            if "micro_photo_case" in request.FILES:
                old_image = report.micro_photo_case
                if old_image and old_image.name:
                    replacement_image_files.append(
                        (old_image.storage, old_image.name, "micro_photo_case")
                    )
                report.micro_photo_case = request.FILES["micro_photo_case"]
            if "micro_photo_core" in request.FILES:
                old_image = report.micro_photo_core
                if old_image and old_image.name:
                    replacement_image_files.append(
                        (old_image.storage, old_image.name, "micro_photo_core")
                    )
                report.micro_photo_core = request.FILES["micro_photo_core"]
            if "micro_other" in request.FILES:
                old_image = report.micro_other
                if old_image and old_image.name:
                    replacement_image_files.append(
                        (old_image.storage, old_image.name, "micro_other")
                    )
                report.micro_other = request.FILES["micro_other"]
            if "micro_nmtp" in request.FILES:
                old_image = report.micro_nmtp
                if old_image and old_image.name:
                    replacement_image_files.append(
                        (old_image.storage, old_image.name, "micro_nmtp")
                    )
                report.micro_nmtp = request.FILES["micro_nmtp"]

            parsed_hidden = {}
            raw_ot = request.POST.get("observation_table", "").strip()
            print(raw_ot)
            if raw_ot:
                try:
                    parsed_hidden = json.loads(raw_ot)
                    if not isinstance(parsed_hidden, dict):
                        parsed_hidden = {}
                except json.JSONDecodeError:
                    parsed_hidden = {}
            parsed_hidden.pop("_workflow", None)

            spec_surface_combined = None
            spec_core_combined = None
            if "spec_surface_scale" in request.POST:
                spec_surface_combined = request.POST.get(
                    "spec_surface_scale", ""
                ).strip()
            if "spec_core_scale" in request.POST:
                spec_core_combined = request.POST.get("spec_core_scale", "").strip()
            if spec_surface_combined is None and parsed_hidden.get("spec_surface"):
                spec_surface_combined = str(
                    parsed_hidden.get("spec_surface", "")
                ).strip()
            if spec_core_combined is None and parsed_hidden.get("spec_core"):
                spec_core_combined = str(parsed_hidden.get("spec_core", "")).strip()

            if parsed_hidden:
                merged_obs = {**(existing_obs or {}), **parsed_hidden}
                summary_block = parsed_hidden.get("summary") or {}
                merged_obs["case_micro"] = summary_block.get(
                    "case_micro",
                    merged_obs.get("case_micro", report.case_micro),
                )
                merged_obs["core_micro"] = summary_block.get(
                    "core_micro",
                    merged_obs.get("core_micro", report.core_micro),
                )
                merged_obs["gbo"] = summary_block.get(
                    "gbo",
                    merged_obs.get("gbo", report.gbo),
                )
                merged_obs["carbide"] = carbide_obs or summary_block.get(
                    "carbide",
                    merged_obs.get("carbide", ""),
                )
                merged_obs["hardness_rows"] = parsed_hidden.get(
                    "hardness_rows",
                    merged_obs.get("hardness_rows", {"surface": [], "core": []}),
                )
                report.observation_table = merged_obs

                if summary_block.get("surface"):
                    report.surface_hardness = str(summary_block["surface"]).strip()
                if summary_block.get("core"):
                    report.core_hardness = str(summary_block["core"]).strip()
                if summary_block.get("depth"):
                    report.effective_case_depth = str(summary_block["depth"]).strip()
                report.case_micro = merged_obs.get("case_micro", report.case_micro)
                report.core_micro = merged_obs.get("core_micro", report.core_micro)
                report.gbo = merged_obs.get("gbo", report.gbo)
            else:
                depth_values = []
                pcd_ids = [str(pid) for pid in (existing_obs.get("pcd_ids") or [])]

                if not pcd_ids:
                    discovered_ids = set()

                    for key in request.POST.keys():
                        m = re.match(r"^pcd_[^_]+_(\d+)$", key)
                        if m:
                            discovered_ids.add(m.group(1))

                    pcd_ids = sorted(discovered_ids, key=int) or ["1"]
                pcd_headers_map = existing_obs.get("pcd_headers", {}) or {}
                pcd_headers_map = {
                    str(pid): pcd_headers_map.get(str(pid), f"PCD {idx + 1}")
                    for idx, pid in enumerate(pcd_ids)
                }
                index = 0
                while True:
                    depth = request.POST.get(f"depth_{index}")
                    if depth is None:
                        break

                    pcd_values = {}
                    for pcd_id in pcd_ids:
                        val = request.POST.get(f"pcd_{index}_{pcd_id}", "")
                        pcd_values[pcd_id] = val.strip() if isinstance(val, str) else ""

                    if len(pcd_ids) == 1 and not pcd_values.get(pcd_ids[0]):
                        pcd_values[pcd_ids[0]] = request.POST.get(
                            f"pcd_{index}", ""
                        ).strip()

                    surface = request.POST.get(f"surface_{index}")
                    core = request.POST.get(f"core_{index}")
                    depth_values.append(
                        {
                            "depth": depth.strip(),
                            "pcd": pcd_values.get(pcd_ids[0], ""),
                            "pcd_values": pcd_values,
                            "surface": (surface or "").strip(),
                            "core": (core or "").strip(),
                        }
                    )
                    index += 1

                ecd_fallback = {}
                for pid in pcd_ids:
                    ecd_fallback[pid] = request.POST.get(
                        f"effective_case_depth_{pid}", ""
                    ).strip()

                report.observation_table = {
                    **(existing_obs or {}),
                    "pcd_ids": pcd_ids,
                    "pcd_headers": pcd_headers_map,
                    "depth_values": depth_values,
                    "effective_case_depth": ecd_fallback,
                    "case_micro": report.case_micro,
                    "core_micro": report.core_micro,
                    "gbo": report.gbo,
                    "carbide": carbide_obs,
                }

            obs_table = dict(report.observation_table or {})
            if spec_surface_combined is not None:
                obs_table["spec_surface"] = spec_surface_combined
            if spec_core_combined is not None:
                obs_table["spec_core"] = spec_core_combined
            report.observation_table = obs_table

            ticket.case_micro_spec = request.POST.get("case_micro_spec", "").strip()
            ticket.core_micro_spec = request.POST.get("core_micro_spec", "").strip()
            ticket_update_fields = ["case_micro_spec", "core_micro_spec"]

            # Surface / core hardness specs (form fields: spec_surface_scale, spec_core_scale)
            if spec_surface_combined is not None:
                spec_surface_min, spec_surface_max = _parse_hardness_spec(
                    spec_surface_combined
                )
                ticket.spec_surface_min = spec_surface_min or None
                ticket.spec_surface_max = spec_surface_max or None
                ticket_update_fields.extend(["spec_surface_min", "spec_surface_max"])
            elif "spec_surface_scale" in request.POST:
                spec_surface_min, spec_surface_max = _parse_hardness_spec(
                    request.POST.get("spec_surface_scale", "")
                )
                ticket.spec_surface_min = spec_surface_min or None
                ticket.spec_surface_max = spec_surface_max or None
                ticket_update_fields.extend(["spec_surface_min", "spec_surface_max"])
            else:
                spec_surface_raw = request.POST.get("spec_surface", "").strip()
                spec_surface_min = request.POST.get("spec_surface_min", "").strip()
                spec_surface_max = request.POST.get("spec_surface_max", "").strip()
                if spec_surface_raw:
                    spec_surface_min, spec_surface_max = _parse_hardness_spec(
                        spec_surface_raw
                    )
                if spec_surface_min:
                    ticket.spec_surface_min = spec_surface_min
                    ticket_update_fields.append("spec_surface_min")
                if spec_surface_max or spec_surface_raw:
                    ticket.spec_surface_max = spec_surface_max
                    ticket_update_fields.append("spec_surface_max")

            if spec_core_combined is not None:
                spec_core_min, spec_core_max = _parse_hardness_spec(spec_core_combined)
                ticket.spec_core_min = spec_core_min or None
                ticket.spec_core_max = spec_core_max or None
                ticket_update_fields.extend(["spec_core_min", "spec_core_max"])
            elif "spec_core_scale" in request.POST:
                spec_core_min, spec_core_max = _parse_hardness_spec(
                    request.POST.get("spec_core_scale", "")
                )
                ticket.spec_core_min = spec_core_min or None
                ticket.spec_core_max = spec_core_max or None
                ticket_update_fields.extend(["spec_core_min", "spec_core_max"])
            else:
                spec_core_raw = request.POST.get("spec_core", "").strip()
                spec_core_min = request.POST.get("spec_core_min", "").strip()
                spec_core_max = request.POST.get("spec_core_max", "").strip()
                if spec_core_raw:
                    spec_core_min, spec_core_max = _parse_hardness_spec(spec_core_raw)
                if spec_core_min:
                    ticket.spec_core_min = spec_core_min
                    ticket_update_fields.append("spec_core_min")
                if spec_core_max or spec_core_raw:
                    ticket.spec_core_max = spec_core_max
                    ticket_update_fields.append("spec_core_max")
            if "spec_gbo" in request.POST:
                ticket.spec_gbo = request.POST.get("spec_gbo", "").strip()
                ticket_update_fields.append("spec_gbo")
            if "spec_carbide" in request.POST:
                ticket.spec_carbide = request.POST.get("spec_carbide", "").strip()
                ticket_update_fields.append("spec_carbide")
            if is_admin and "disposition" in request.POST:
                report.disposition = request.POST.get("disposition", "").strip()
            report.instruments_used = request.POST.getlist("instruments_used")
            if not report.submitted_by:
                report.submitted_by = request.user.username

            try:
                resubmitted_at = timezone.now()
                correction_details = request.POST.get(
                    "correction_details", ""
                ).strip()
                actor_name = (
                    getattr(employee, "employee_name", "")
                    or getattr(request.user, "get_full_name", lambda: "")()
                    or request.user.username
                )
                with transaction.atomic():
                    latest_report = (
                        MetallurgyReport.objects.select_for_update()
                        .get(pk=report.pk)
                    )
                    workflow = get_report_workflow(latest_report)
                    if not is_admin and workflow["status"] not in {
                        "CREATED",
                        "REJECTED",
                    }:
                        return HttpResponseForbidden(
                            "This report is no longer open for operator changes."
                        )
                    if (
                        workflow_action == "resubmit"
                        and workflow["status"] != "REJECTED"
                    ):
                        return HttpResponseBadRequest(
                            "This report is no longer awaiting correction."
                        )

                    latest_observation = latest_report.observation_table or {}
                    updated_observation = dict(report.observation_table or {})
                    if REPORT_WORKFLOW_KEY in latest_observation:
                        updated_observation[REPORT_WORKFLOW_KEY] = (
                            latest_observation[REPORT_WORKFLOW_KEY]
                        )
                    report.observation_table = updated_observation
                    if deleted_photo_changes:
                        record_report_workflow_event(
                            report,
                            workflow["status"],
                            {
                                "event": "photos_removed",
                                "at": timezone.now().isoformat(),
                                "by": actor_name,
                                "username": request.user.username,
                                "photos": deleted_photo_changes,
                            },
                        )
                    update_fields = [
                        "surface_hardness",
                        "core_hardness",
                        "effective_case_depth",
                        "case_micro",
                        "core_micro",
                        "gbo",
                        "remarks",
                        "micro_case_magnification",
                        "micro_core_magnification",
                        "micro_gbo_magnification",
                        "micro_carbide_magnification",
                        "cut_off_value",
                        "micro_photo_case",
                        "micro_photo_core",
                        "micro_other",
                        "micro_nmtp",
                        "observation_table",
                        "instruments_used",
                        "submitted_by",
                    ]
                    if is_admin:
                        update_fields.append("disposition")

                    ticket_update_fields = list(dict.fromkeys(ticket_update_fields))
                    audit_fields = sorted(
                        (set(request.POST.keys()) | set(request.FILES.keys()))
                        - {
                            "csrfmiddlewaretoken",
                            "workflow_action",
                            "correction_details",
                        }
                        - {
                            f"{REPORT_IMAGE_DELETE_PREFIX}{field_name}"
                            for field_name in REPORT_IMAGE_FIELDS
                        }
                    )
                    if workflow_action == "resubmit":
                        report.verified_by = None
                        report.approved_by = None
                        ticket.verified_by = None
                        ticket.approved_by = None
                        ticket_update_fields.extend(["verified_by", "approved_by"])
                        correction_details = (
                            correction_details
                            or (
                                "Admin resubmitted the report."
                                if is_admin
                                else "Operator resubmitted the report."
                            )
                        )
                        record_report_workflow_event(
                            report,
                            "RESUBMITTED",
                            {
                                "event": "resubmitted",
                                "at": resubmitted_at.isoformat(),
                                "by": actor_name,
                                "username": request.user.username,
                                "details": correction_details,
                                "admin_action": is_admin,
                                "admin_override": is_admin,
                                "fields_changed": audit_fields if is_admin else [],
                            },
                        )
                        update_fields.extend(["verified_by", "approved_by"])
                    elif is_admin:
                        record_report_workflow_event(
                            report,
                            workflow["status"],
                            {
                                "event": "admin_report_updated",
                                "at": resubmitted_at.isoformat(),
                                "by": actor_name,
                                "username": request.user.username,
                                "details": "Admin updated report data.",
                                "fields_changed": audit_fields,
                                "admin_override": False,
                            },
                        )
                    elif workflow["status"] == "REJECTED":
                        record_report_workflow_event(
                            report,
                            "REJECTED",
                            {
                                "event": "correction_saved",
                                "at": resubmitted_at.isoformat(),
                                "by": actor_name,
                                "username": request.user.username,
                                "details": (
                                    correction_details or "Operator saved corrections."
                                ),
                            },
                        )

                    report.save(update_fields=update_fields)
                    ticket.save(update_fields=list(dict.fromkeys(ticket_update_fields)))
                for field_name in requested_image_deletions:
                    logger.info(
                        "Cleared report image model field for report %s field %s.",
                        report_register_no,
                        field_name,
                    )
                try:
                    _sync_specpartmaster(ticket, ticket_update_fields)
                except Exception:
                    logger.exception(
                        "Could not synchronize Specpartmaster for report %s.",
                        report_register_no,
                    )
                try:
                    CreateLog(
                        request,
                        "1",
                        f"Updated metallurgy report for ticket {report_register_no}",
                    )
                except Exception:
                    logger.exception(
                        "Report %s was saved, but its audit log could not be saved.",
                        report_register_no,
                    )
                if workflow_action == "resubmit":
                    transaction.on_commit(
                        lambda: notify_metallurgy_report_resubmitted(
                            ticket,
                            report,
                            actor_name,
                            resubmitted_at,
                            correction_details,
                            request=request,
                        ),
                        robust=True,
                    )
                    messages.success(request, "Report resubmitted for verification.")
                else:
                    messages.success(request, "Report updated successfully.")
                for storage, name in image_files_to_delete:
                    transaction.on_commit(
                        lambda storage=storage, name=name: _delete_stored_report_image(
                            storage,
                            name,
                        ),
                        robust=True,
                    )
                for storage, name, field_name in replacement_image_files:
                    if name:
                        logger.info(
                            "Scheduling replaced report image cleanup for report %s field %s.",
                            report_register_no,
                            field_name,
                        )
                        transaction.on_commit(
                            lambda storage=storage, name=name: _delete_stored_report_image(
                                storage,
                                name,
                            ),
                            robust=True,
                        )
                return redirect(
                    "view_metallurgy_report",
                    report_register_no=report_register_no,
                )
            except Exception as e:
                logger.exception(
                    "Failed to save metallurgy report for ticket %s.",
                    report_register_no,
                )
                try:
                    CreateLog(
                        request,
                        "2",
                        f"Failed to save metallurgy report for ticket {report_register_no}: {str(e)}",
                    )
                except Exception:
                    logger.exception(
                        "Could not save the report update failure log for ticket %s.",
                        report_register_no,
                    )
                messages.error(
                    request,
                    "Failed to update report. Please try again.",
                )
                return redirect(
                    "view_metallurgy_report",
                    report_register_no=report_register_no,
                )

        # GET mode
        ticket.refresh_from_db()
        ticket = _ticket_master_fallback(ticket)
        obs_ctx = _build_observation_context(report)
        obs_data = obs_ctx["obs_data"]

        approval_users = approval_users_qs_for_ticket(ticket)
        # ---------------- Instrument Filter ----------------
        instrument_filter = {
            "plant": ticket.plant,
        }

        # Division-wise plants
        if ticket.division:
            instrument_filter["division"] = ticket.division

        instrument_choices = MetallurgyInstrument.objects.filter(
            **instrument_filter
        ).order_by("instrument_id")

        previous_verify_report, next_verify_report = (
            _get_adjacent_verification_reports(report)
        )

        next_approve_report = (
            MetallurgyReport.objects.filter(
                ticket__plant=ticket.plant,
                ticket__division=ticket.division,
            )
            .filter(
                ~Q(verified_by__isnull=True),
                ~Q(verified_by=""),
            )
            .filter(
                Q(approved_by__isnull=True) | Q(approved_by=""),
            )
            .exclude(ticket__report_register_no=report_register_no)
            .order_by("-inspected_date")
            .values_list("ticket__report_register_no", flat=True)
            .first()
        )   

        workflow = get_report_workflow(report)
        if workflow["status"] == "REJECTED":
            previous_verify_report = None
            next_verify_report = None
            next_approve_report = None

        can_edit_report = is_admin or (
            employee_can_operate_metallurgy(employee)
            and employee_can_correct_report(employee, report)
            and workflow["status"] in {"CREATED", "REJECTED"}
        )
        can_resubmit_report = (
            can_edit_report and workflow["status"] == "REJECTED"
        )
        can_verify_report = ticket_in_scope and (
            is_admin
            or (
                employee_can_verify_metallurgy(employee)
                and workflow["status"] in {"SUBMITTED", "RESUBMITTED"}
            )
        )
        can_approve_report = ticket_in_scope and (
            is_admin
            or (
                employee_can_approve_metallurgy(employee)
                and workflow["status"] == "VERIFIED"
            )
        )
        can_reject_report = ticket_in_scope and (
            is_admin
            or (
                employee_can_verify_metallurgy(employee)
                and workflow["status"] in {"SUBMITTED", "RESUBMITTED"}
            )
        )
        can_reject_approval = ticket_in_scope and (
            is_admin
            or (
                employee_can_approve_metallurgy(employee)
                and workflow["status"] == "VERIFIED"
            )
        )

        return render(
            request,
            "metallurgy/view_report.html",
            {
                "report": report,
                "ticket": ticket,
 "show_gbo": bool(
    ticket.spec_gbo
    and str(ticket.spec_gbo).strip().upper() != "NA"
),

"show_carbide": bool(
    ticket.spec_carbide
    and str(ticket.spec_carbide).strip().upper() != "NA"
),
                "depth_rows": obs_ctx["depth_rows"],
                "depth_labels": obs_ctx["depth_labels"],
                "pcd_values": obs_ctx["pcd_values"],
                "pcd_headers": obs_ctx["pcd_headers"],
                "pcd_ids": obs_ctx["pcd_ids"],
                "pcd_columns": obs_ctx["pcd_columns"],
                "primary_pcd_id": obs_ctx["primary_pcd_id"],
                "ecd_map": obs_ctx["ecd_map"],
                "spec_ecd_map": obs_ctx["spec_ecd_map"],
                "master_spec_ecd": obs_ctx["master_spec_ecd"],
                "hardness_blank_rowspan": obs_ctx["hardness_blank_rowspan"],
                "spec_surface_display": obs_ctx["spec_surface_display"],
                "spec_core_display": obs_ctx["spec_core_display"],
                "observation_snapshot": obs_data,
                "case_micro": (
                    obs_data.get("case_micro") or report.case_micro or ""
                ),
                "core_micro": (
                    obs_data.get("core_micro") or report.core_micro or ""
                ),
                "gbo": obs_data.get("gbo") or report.gbo or "",
                "carbide": (
                    obs_data.get("carbide") or report.carbide_micro or ""
                ),
                "carbide_value": (
                    obs_data.get("carbide") or report.carbide_micro or ""
                ),
                "instrument_table": report.instruments_used or [],
                "approval_users": approval_users,
                "user_role": user_role,
                "workflow_status": workflow["status"],
                "workflow_history": workflow["history"],
                "rejection_reason": workflow.get("latest_rejection_reason", ""),
                "is_metallurgy_admin": is_admin,
                "can_edit_report": can_edit_report,
                "can_correct_report": can_resubmit_report,
                "can_resubmit_report": can_resubmit_report,
                "can_verify_report": can_verify_report,
                "can_approve_report": can_approve_report,
                "can_reject_report": can_reject_report,
                "can_reject_approval": can_reject_approval,
                "can_accept_report": can_verify_report,
                "metallurgy_ajax_urls": {
                    "verify": reverse(
                        "verify_ticket", args=[ticket.report_register_no]
                    ),
                    "approve": reverse(
                        "approve_ticket", args=[ticket.report_register_no]
                    ),
                },
                "instrument_choices": instrument_choices,
                "previous_verify_report": previous_verify_report,
                "next_verify_report": next_verify_report,
                "next_approve_report": next_approve_report,
                "report_image_attachments": _build_report_image_attachments(report),
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


@login_required
def verify_ticket(request, report_register_no):
    """Accept a submitted report for final approval."""
    if request.method != "POST":
        return JsonResponse({"status": "error", "message": "Invalid request"}, status=400)

    employee = Employee.objects.filter(employee_code=request.user).first()
    is_admin = employee_is_metallurgy_admin(employee)
    if not employee or not (is_admin or employee_can_verify_metallurgy(employee)):
        return HttpResponseForbidden("You are not allowed to accept reports.")

    ticket = get_object_or_404(
        MetallurgyTicket, report_register_no=report_register_no
    )
    if not employee_in_ticket_scope(request, employee, ticket):
        return HttpResponseForbidden("This ticket is outside your plant or division.")
    report = getattr(ticket, "report", None)
    if not report:
        return JsonResponse(
            {"status": "error", "message": "The report has not been submitted."},
            status=400,
        )

    payload = {}
    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except json.JSONDecodeError:
        return JsonResponse(
            {"status": "error", "message": "Invalid request data."}, status=400
        )

    current_status = get_report_workflow(report)["status"]
    allowed_statuses = {"SUBMITTED", "RESUBMITTED"}
    if not is_admin and current_status not in allowed_statuses:
        return JsonResponse(
            {"status": "error", "message": "This report is not pending verification."},
            status=400,
        )

    approval_user_id = payload.get("approval_user_id")
    if approval_user_id:
        met_apr_usr = (
            approval_users_qs_for_ticket(ticket).filter(id=approval_user_id).first()
        )
        if not met_apr_usr:
            return JsonResponse(
                {
                    "status": "error",
                    "message": "Invalid approval user for this plant.",
                },
                status=400,
            )
        verified_by = met_apr_usr.employee_name
    elif is_admin:
        verified_by = (
            getattr(employee, "employee_name", "") or request.user.username
        )
    else:
        return JsonResponse(
            {"status": "error", "message": "Select a user for verification."},
            status=400,
        )

    verified_at = timezone.now()
    with transaction.atomic():
        report = MetallurgyReport.objects.select_for_update().get(pk=report.pk)
        current_status = get_report_workflow(report)["status"]
        if not is_admin and current_status not in allowed_statuses:
            return JsonResponse(
                {
                    "status": "error",
                    "message": "This report is no longer pending verification.",
                },
                status=400,
            )
        record_report_workflow_event(
            report,
            "VERIFIED",
            {
                "event": "verified",
                "at": verified_at.isoformat(),
                "by": verified_by,
                "username": request.user.username,
                "admin_override": bool(
                    is_admin and current_status not in allowed_statuses
                ),
            },
        )
        report.verified_by = verified_by
        report.approved_by = None
        report.save(
            update_fields=["verified_by", "approved_by", "observation_table"]
        )
        ticket.verified_by = verified_by
        ticket.approved_by = None
        ticket.save(update_fields=["verified_by", "approved_by"])

    return JsonResponse({"status": "success", "verified_by": verified_by})


@login_required(login_url="signin")
def approve_ticket(request, report_register_no):
    """Finalize a metallurgy report after verifier acceptance."""
    employee = Employee.objects.filter(employee_code=request.user).first()
    is_admin = employee_is_metallurgy_admin(employee)
    if not employee or not (is_admin or employee_can_approve_metallurgy(employee)):
        return HttpResponseForbidden("You are not allowed to approve reports.")
    ticket = get_object_or_404(MetallurgyTicket, report_register_no=report_register_no)
    if not employee_in_ticket_scope(request, employee, ticket):
        return HttpResponseForbidden("This ticket is outside your plant or division.")
    report = getattr(ticket, "report", None)
    if not report:
        return JsonResponse(
            {"status": "error", "message": "The report has not been submitted."},
            status=400,
        )

    if request.method != "POST":
        return JsonResponse({"status": "error", "message": "Invalid request"}, status=400)

    current_status = get_report_workflow(report)["status"]
    if not is_admin and current_status != "VERIFIED":
        return JsonResponse(
            {"status": "error", "message": "This report is not pending approval."},
            status=400,
        )
    payload = {}
    try:
        payload = json.loads(request.body.decode("utf-8")) if request.body else {}
    except json.JSONDecodeError:
        return JsonResponse(
            {"status": "error", "message": "Invalid request data."}, status=400
        )

    approval_user_id = payload.get("approval_user_id")
    if approval_user_id:
        met_apr_usr = (
            approval_users_qs_for_ticket(ticket).filter(id=approval_user_id).first()
        )
        if not met_apr_usr:
            return JsonResponse(
                {
                    "status": "error",
                    "message": "Invalid approval user for this plant.",
                },
                status=400,
            )
        approved_by = met_apr_usr.employee_name
    elif is_admin:
        approved_by = getattr(employee, "employee_name", "") or request.user.username
    else:
        return JsonResponse(
            {"status": "error", "message": "Select a user for approval."},
            status=400,
        )

    approved_at = timezone.now()
    approval_event_id = str(uuid4())
    with transaction.atomic():
        report = MetallurgyReport.objects.select_for_update().get(pk=report.pk)
        current_status = get_report_workflow(report)["status"]
        if not is_admin and current_status != "VERIFIED":
            return JsonResponse(
                {
                    "status": "error",
                    "message": "This report is no longer pending approval.",
                },
                status=400,
            )
        record_report_workflow_event(
            report,
            "APPROVED",
            {
                "event": "approved",
                "event_id": approval_event_id,
                "at": approved_at.isoformat(),
                "by": approved_by,
                "username": request.user.username,
                "admin_override": bool(is_admin and current_status != "VERIFIED"),
            },
        )
        report.approved_by = approved_by
        report.save(update_fields=["approved_by", "observation_table"])
        ticket.approved_by = approved_by
        ticket.save(update_fields=["approved_by"])

    transaction.on_commit(
        lambda: queue_metallurgy_notification(
            report,
            approval_event_id,
            MetallurgyNotification.TYPE_ACCEPTED_PDF,
            request=request,
        ),
        robust=True,
    )

    return JsonResponse({"status": "success", "approved_by": approved_by})


@login_required(login_url="signin")
def solve_metallurgy_ticket(request):
    """Display and handle selection of metallurgy tickets for solving."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    is_admin = employee_is_metallurgy_admin(employee)
    if user_role in [
        "1",
        "2",
        "3a",
        "3b",
        "3c",
        "4a",
        "4b",
        "4c",
        "5a",
        "5b",
        "6",
    ] or is_admin:
        if is_admin:
            plant_filter = {}
        else:
            if not employee_can_operate_metallurgy(employee):
                return HttpResponseForbidden(
                    "Only Metallurgy Operators can work on inspection tickets."
                )
            plant_obj, plant_code, division_obj = get_scope(
                request, employee, user_role
            )
            if not plant_obj:
                return redirect("select_plant")
            plant_filter = build_filter(plant_obj, plant_code, division_obj)
        tickets = MetallurgyTicket.objects.filter(
            **plant_filter, status__in=["created", "received"]
        ).order_by("-id")
        reports_query = MetallurgyReport.objects.select_related("ticket").filter(
            **plant_filter
        )
        if not is_admin:
            reports_query = reports_query.filter(submitted_by=request.user.username)
        operator_reports = []
        for operator_report in reports_query.order_by("-submitted_at"):
            workflow = get_report_workflow(operator_report)
            operator_report.workflow_status = workflow["status"]
            operator_report.rejection_reason = workflow.get(
                "latest_rejection_reason", ""
            )
            if is_admin or workflow["status"] in {"CREATED", "REJECTED"}:
                operator_reports.append(operator_report)
        if request.method == "POST":
            selected_ref = request.POST.get("reference_no")
            if selected_ref:
                return redirect("fill_metallurgy_form", report_register_no=selected_ref)

        return render(
            request,
            "metallurgy_operator/solve_ticket_refernce.html",
            {
                "tickets": tickets,
                "operator_reports": operator_reports,
                "can_manage_tickets": can_manage_metallurgy_tickets(employee),
                "is_metallurgy_admin": is_admin,
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


def _build_metallurgy_pdf_context(report):
    ticket = report.ticket
    instrument_filter = {
        "plant": ticket.plant,
    }
    if ticket.division:
        instrument_filter["division"] = ticket.division
    instrument_choices = MetallurgyInstrument.objects.filter(
        **instrument_filter
    ).order_by("instrument_id")
    ticket = _ticket_master_fallback(report.ticket)
    obs_ctx = _build_observation_context(report)
    obs_data = obs_ctx["obs_data"]
    plant = ticket.plant
    division = ticket.division
    prefix_obj = PlantReportPrefix.objects.filter(
        plant=plant,
        is_active=True,
    ).first()
    prefix = prefix_obj.prefix if prefix_obj else "HT"
    report_prefix = f"{prefix}/IR-01"
    plant_name = plant.name if plant else "L.G.BALAKRISHNAN & BROS LTD"
    if division:
        plant_header = f"{plant_name} - {division.name}"
    else:
        plant_header = plant_name

    return {
        "report": report,
        "ticket": ticket,
        "show_gbo_carbide": bool(
            (ticket.spec_gbo and str(ticket.spec_gbo).strip())
            or (ticket.spec_carbide and str(ticket.spec_carbide).strip())
        ),
        "depth_rows": obs_ctx["depth_rows"],
        "visible_depth_rows": obs_ctx.get(
            "visible_depth_rows", obs_ctx["depth_rows"]
        ),
        "obs_table_split": obs_ctx.get("obs_table_split", False),
        "obs_depth_left": obs_ctx.get(
            "obs_depth_left", obs_ctx.get("visible_depth_rows", [])
        ),
        "obs_depth_right": obs_ctx.get("obs_depth_right", []),
        "hardness_blank_rowspan": obs_ctx.get("hardness_blank_rowspan", 0),
        "spec_surface_display": obs_ctx["spec_surface_display"],
        "spec_core_display": obs_ctx["spec_core_display"],
        "pcd_columns": obs_ctx["pcd_columns"],
        "carbide": obs_data.get("carbide", "-"),
        "instrument_table": report.instruments_used or [],
        "surface_values": [row["surface"] for row in obs_ctx["depth_rows"]],
        "core_values": [row["core"] for row in obs_ctx["depth_rows"]],
        "chart_depths": [row["depth"] for row in obs_ctx["depth_rows"]],
        "chart_pcd_series": [
            {
                "label": column["label"],
                "values": [
                    next(
                        (
                            cell["value"]
                            for cell in row["pcd_cells"]
                            if str(cell["id"]) == str(column["id"])
                        ),
                        "",
                    )
                    for row in obs_ctx["depth_rows"]
                ],
            }
            for column in obs_ctx["pcd_columns"]
        ],
        "chart_cutoff": report.cut_off_value if report.cut_off_value else 550,
        "plant_header": plant_header,
        "division": division,
        "plant_name": plant_name,
        "report_prefix": report_prefix,
        "instrument_choice": instrument_choices,
    }


@login_required(login_url="signin")
def export_metallurgy_pdf(request, report_register_no):
    """Render a print-ready HTML page matching the Excel template layout."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id

    if user_role not in ["1", "2", "3a", "3b", "4a", "4b", "4c", "5a", "5b", "6"]:
        AssetLogs.log(request, "2", "Unauthorized access to export_metallurgy_pdf")
        logout(request)
        return redirect("signin")

    report = get_object_or_404(
        MetallurgyReport, ticket__report_register_no=report_register_no
    )
    return render(
        request,
        "metallurgy/pdf_report.html",
        _build_metallurgy_pdf_context(report),
    )
