"""Django views for managing plant email configurations."""

import json

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from Accounts.models import Plant, Employee, Division
from Core.utils.createLog import CreateLog
from ..models.extra import PlantMailConfig, MenuMaster

PPALAYAM_PLANT_CODE = "123"
PPALAYAM_DIVISION_CODES = ["0173", "0202", "0203", "0209"]


def get_divisions_for_plant(plant):
    """Return configured divisions for plant-level mail setup."""
    if plant.code != PPALAYAM_PLANT_CODE:
        return []
    divisions = Division.objects.filter(code__in=PPALAYAM_DIVISION_CODES)
    division_by_code = {division.code: division for division in divisions}
    return [
        division_by_code[code]
        for code in PPALAYAM_DIVISION_CODES
        if code in division_by_code
    ]


def update_aggregate_config(plant, menu):
    """Backward compatibility helper (no-op for JSON map storage)."""
    return


@login_required
def plant_mail_config_list(request):
    """View to list plant email configurations for each menu, ."""

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id

    if user_role == "2":
        plants = Plant.objects.all().order_by("code")
        menus = MenuMaster.objects.all()
    else:
        plants = Plant.objects.filter(code=employee.plant.code)
        # Only menus assigned to this plant
        menus = MenuMaster.objects.filter(
            plantmenupermission__plant=employee.plant
        ).distinct()

    data = []

    for menu in menus:
        rows = []

        for plant in plants:
            divisions = get_divisions_for_plant(plant)
            plant_level_config = PlantMailConfig.objects.filter(
                plant=plant, menu=menu
            ).first()
            if divisions:
                for division in divisions:
                    rows.append(
                        {
                            "plant": plant,
                            "division": division,
                            "config": plant_level_config,
                            "division_to": (
                                plant_level_config.get_division_to_list(division.code)
                                if plant_level_config
                                else []
                            ),
                            "division_cc": (
                                plant_level_config.get_division_cc_list(division.code)
                                if plant_level_config
                                else []
                            ),
                        }
                    )
                continue

            rows.append(
                {"plant": plant, "division": None, "config": plant_level_config}
            )

        data.append({"menu": menu, "rows": rows})

    return render(request, "Emailforplant/add_emailid's.html", {"data": data})


def edit_plant_mail_config(request, plant_code, menu_code, division_code=None):
    """View to edit email configuration for a specific plant and menu."""

    plant = get_object_or_404(Plant, code=plant_code)
    menu = get_object_or_404(MenuMaster, code=menu_code)

    divisions = get_divisions_for_plant(plant)
    selected_division = None

    if division_code:
        selected_division = get_object_or_404(Division, code=division_code)

        if selected_division not in divisions:
            selected_division = None

    # GET EXISTING CONFIG
    config = PlantMailConfig.objects.filter(
        plant=plant,
        menu=menu,
    ).first()

    if request.method == "POST":

        def parse_tagify(field_name):
            raw_value = request.POST.get(field_name)

            if not raw_value:
                return ""

            try:
                data = json.loads(raw_value)
                return ",".join(
                    [item["value"].strip() for item in data if item.get("value")]
                )
            except Exception:
                return raw_value

        try:

            # CREATE ONLY IF NOT EXISTS
            if not config:
                config = PlantMailConfig.objects.create(
                    plant=plant,
                    menu=menu,
                    division=None,
                    to_emails="",
                    cc_emails="",
                    bcc_emails="",
                )

            to_values = parse_tagify("to_emails")
            cc_values = parse_tagify("cc_emails")
            bcc_values = parse_tagify("bcc_emails")

            # DIVISION-WISE STORAGE
            if divisions and selected_division:

                config.set_division_emails(
                    "to_emails",
                    selected_division.code,
                    to_values.split(",") if to_values else [],
                )

                config.set_division_emails(
                    "cc_emails",
                    selected_division.code,
                    cc_values.split(",") if cc_values else [],
                )

                config.set_division_emails(
                    "bcc_emails",
                    selected_division.code,
                    bcc_values.split(",") if bcc_values else [],
                )

            # NORMAL STORAGE
            else:
                config.to_emails = to_values
                config.cc_emails = cc_values
                config.bcc_emails = bcc_values

            config.division = None
            config.save()

            CreateLog(
                request,
                "1",
                f"Edited plant mail config for {plant_code} - {menu_code}",
            )

            return redirect("plant_mail_config_list")

        except Exception as e:

            CreateLog(
                request,
                "2",
                f"Failed to edit plant mail config for "
                f"{plant_code} - {menu_code}: {str(e)}",
            )

            raise

    return render(
        request,
        "Emailforplant/edit_email_id's.html",
        {
            "plant": plant,
            "menu": menu,
            "selected_division": selected_division,
            "config": config,
            "initial_to": (
                ",".join(config.get_division_to_list(selected_division.code))
                if (config and selected_division)
                else (config.to_emails if config else "")
            ),
            "initial_cc": (
                ",".join(config.get_division_cc_list(selected_division.code))
                if (config and selected_division)
                else (config.cc_emails if config else "")
            ),
            "initial_bcc": (
                ",".join(config.get_division_bcc_list(selected_division.code))
                if (config and selected_division)
                else (config.bcc_emails if config else "")
            ),
        },
    )
