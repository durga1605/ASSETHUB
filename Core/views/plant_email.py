"""Django views for managing plant email configurations."""

import json

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from Accounts.models import Plant, Employee
from Core.utils.createLog import CreateLog
from ..models.extra import PlantMailConfig, MenuMaster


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
            config = PlantMailConfig.objects.filter(plant=plant, menu=menu).first()

            rows.append({"plant": plant, "config": config})

        data.append({"menu": menu, "rows": rows})

    return render(request, "Emailforplant/add_emailid's.html", {"data": data})


def edit_plant_mail_config(request, plant_code, menu_code):
    """View to edit email configuration for a specific plant and menu."""
    plant = get_object_or_404(Plant, code=plant_code)
    menu = get_object_or_404(MenuMaster, code=menu_code)

    config, _ = PlantMailConfig.objects.get_or_create(plant=plant, menu=menu)

    if request.method == "POST":

        def parse_tagify(field_name):
            raw_value = request.POST.get(field_name)

            if not raw_value:
                return ""

            try:
                data = json.loads(raw_value)
                return ",".join([item["value"] for item in data])
            except Exception:
                return raw_value

        try:
            config.to_emails = parse_tagify("to_emails")
            config.cc_emails = parse_tagify("cc_emails")
            config.bcc_emails = parse_tagify("bcc_emails")

            config.save()

            CreateLog(
                request, "1", f"Edited plant mail config for {plant_code} - {menu_code}"
            )
            return redirect("plant_mail_config_list")
        except Exception as e:
            CreateLog(
                request,
                "2",
                f"Failed to edit plant mail config for {plant_code} - {menu_code}: {str(e)}",
            )
            raise

    return render(
        request,
        "Emailforplant/edit_email_id's.html",
        {"plant": plant, "menu": menu, "config": config},
    )
