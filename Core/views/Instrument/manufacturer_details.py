"""Views for managing manufacturer details."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from Accounts.models import Division, Employee, Plant
from Core.utils.createLog import CreateLog

from ...models.extra import AssetLogs
from ...models.instruments import ManufacturerDetails

READ_ONLY_ROLES = ["1"]


@login_required(login_url="signin")
def add_manufacturer(request):
    """Add Manufacturer Master."""

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    allowed_roles = [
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
    ]

    if user_role not in allowed_roles:
        AssetLogs.log(request, "2", "Unauthorized access to Manufacturer Master")
        return redirect("signin")

    # -----------------------------
    # Plant Filter
    # -----------------------------

    if user_role in ["2", "4b"]:

        if not selected_plant:
            return redirect("select_plant")

        plant_filter = {"plant__code": selected_plant}
        plant_code = selected_plant

    else:

        plant_filter = {"plant": employee.plant}
        plant_code = employee.plant.code

    # -----------------------------
    # Division Filter
    # -----------------------------

    if plant_code == "123":

        if user_role == "2":
            selected_division = request.session.get("selected_division")
        else:
            selected_division = employee.division.code

    else:
        selected_division = None

    manufacturer_filter = plant_filter.copy()

    if plant_code == "123" and selected_division:
        manufacturer_filter["division__code"] = selected_division

    # -----------------------------
    # SAVE
    # -----------------------------

    if request.method == "POST":
        manufacturer_ids = request.POST.getlist("manufacturer_id[]")
        manufacturer_names = request.POST.getlist("manufacturer_name[]")
        manufacturer_remarks = request.POST.getlist("manufacturer_remarks[]")

        if not manufacturer_names:

            messages.error(request, "Please enter at least one manufacturer.")

            return redirect("add_manufacturer")

        plant = Plant.objects.get(code=plant_code)

        division = None

        if plant_code == "123":
            division = Division.objects.get(code=selected_division)

        for index, name in enumerate(manufacturer_names):

            manufacturer_id = manufacturer_ids[index].strip().upper()
            name = manufacturer_names[index].strip().upper()

            remarks = ""

            if index < len(manufacturer_remarks):
                remarks = manufacturer_remarks[index].strip().upper()

            if not name:
                continue
            duplicate = ManufacturerDetails.objects.filter(
                manufacturer_id=manufacturer_id,
                **manufacturer_filter,
            ).exists()

            if duplicate:
                messages.error(
                    request,
                    f"Manufacturer ID '{manufacturer_id}' already exists.",
                )
                try:

                    CreateLog(
                        request,
                        "ERROR",
                        f"Duplicate Manufacturer id: {manufacturer_id}",
                    )

                except Exception as traceback:

                    CreateLog(request, "ERROR", str(traceback))

                return redirect("add_manufacturer")

            ManufacturerDetails.objects.create(
                plant=plant,
                division=division,
                manufacturer_id=manufacturer_id,
                manufacturer_name=name,
                manufacturer_remarks=remarks,
            )

            try:

                CreateLog(
                    request,
                    "INFO",
                    f"Manufacturer Created : {name}",
                )

            except Exception as ex:

                CreateLog(request, "ERROR", str(ex))

        messages.success(request, "Manufacturer(s) added successfully.")

        return redirect("add_manufacturer")

    manufacturers = ManufacturerDetails.objects.filter(**manufacturer_filter).order_by(
        "manufacturer_name"
    )

    return render(
        request,
        "instrumentcalib/manufacturer_master.html",
        {
            "page_title": "Manufacturer Master",
            "manufacturers": manufacturers,
        },
    )


@login_required(login_url="signin")
def edit_manufacturer(request, manufacturer_id):
    """Edit Manufacturer."""

    if request.method != "POST":
        return JsonResponse(
            {"error": "Invalid request"},
            status=400,
        )

    employee = Employee.objects.get(employee_code=request.user)

    manufacturer = get_object_or_404(
        ManufacturerDetails,
        id=manufacturer_id,
    )
    manufacturer_id_value = request.POST.get("manufacturer_id", "").strip().upper()

    manufacturer_name = request.POST.get("manufacturer_name", "").strip().upper()

    manufacturer_remarks = request.POST.get("manufacturer_remarks", "").strip().upper()
    if not manufacturer_id_value:
        return JsonResponse(
            {"error": "Manufacturer ID is required."},
            status=400,
        )
    if not manufacturer_name:

        return JsonResponse(
            {"error": "Manufacturer name is required."},
            status=400,
        )
    duplicate_id = (
        ManufacturerDetails.objects.exclude(id=manufacturer_id)
        .filter(
            manufacturer_id=manufacturer_id_value,
            plant=employee.plant,
        )
        .exists()
    )

    if duplicate_id:
        return JsonResponse(
            {"error": "Manufacturer ID already exists."},
            status=400,
        )
    duplicate = (
        ManufacturerDetails.objects.exclude(id=manufacturer_id)
        .filter(
            manufacturer_name=manufacturer_name,
            plant=employee.plant,
        )
        .exists()
    )

    if duplicate:

        return JsonResponse(
            {"error": "Manufacturer already exists."},
            status=400,
        )
    manufacturer.manufacturer_id = manufacturer_id_value
    manufacturer.manufacturer_name = manufacturer_name
    manufacturer.manufacturer_remarks = manufacturer_remarks

    manufacturer.save()

    try:

        CreateLog(
            request,
            "INFO",
            f"Manufacturer Updated : {manufacturer_name}",
        )

    except Exception as ex:

        CreateLog(request, "ERROR", str(ex))

    return JsonResponse({"success": True})


@login_required(login_url="signin")
def delete_manufacturer(request, manufacturer_id):
    """Delete Manufacturer."""

    if request.method != "POST":

        return JsonResponse(
            {"error": "Invalid request"},
            status=400,
        )

    manufacturer = get_object_or_404(
        ManufacturerDetails,
        id=manufacturer_id,
    )

    manufacturer_name = manufacturer.manufacturer_name

    manufacturer.delete()

    try:

        CreateLog(
            request,
            "INFO",
            f"Manufacturer Deleted : {manufacturer_name}",
        )

    except Exception as ex:

        CreateLog(request, "ERROR", str(ex))

    return JsonResponse({"success": True})
