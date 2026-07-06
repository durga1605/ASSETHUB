"""Views for managing calibration supplier details."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from Accounts.models import Division, Employee, Plant
from Core.utils.createLog import CreateLog

from ...models.extra import AssetLogs
from ...models.instruments import CalibrationSupplierDetails

READ_ONLY_ROLES = ["1"]


@login_required(login_url="signin")
def add_calibration_supplier(request):
    """Add Calibration Supplier Master."""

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
        AssetLogs.log(
            request,
            "2",
            "Unauthorized access to Calibration Supplier Master",
        )
        return redirect("signin")

    # ---------------------------------
    # Plant Filter
    # ---------------------------------

    if user_role in ["2", "4b"]:

        if not selected_plant:
            return redirect("select_plant")

        plant_filter = {"plant__code": selected_plant}
        plant_code = selected_plant

    else:

        plant_filter = {"plant": employee.plant}
        plant_code = employee.plant.code

    # ---------------------------------
    # Division Filter
    # ---------------------------------

    if plant_code == "123":

        if user_role == "2":
            selected_division = request.session.get("selected_division")
        else:
            selected_division = employee.division.code

    else:

        selected_division = None

    supplier_filter = plant_filter.copy()

    if plant_code == "123" and selected_division:
        supplier_filter["division__code"] = selected_division

    # ---------------------------------
    # SAVE
    # ---------------------------------

    if request.method == "POST":
        supplier_ids = request.POST.getlist("calibration_supplier_id[]")
        supplier_names = request.POST.getlist("calibration_supplier_name[]")
        supplier_remarks = request.POST.getlist("calibration_supplier_remarks[]")

        if not supplier_names:

            messages.error(
                request,
                "Please enter at least one calibration supplier.",
            )

            return redirect("add_calibration_supplier")

        plant = Plant.objects.get(code=plant_code)

        division = None

        if plant_code == "123":
            division = Division.objects.get(code=selected_division)

        for index, name in enumerate(supplier_names):

            supplier_id = supplier_ids[index].strip().upper()
            name = supplier_names[index].strip().upper()

            remarks = ""
            if index < len(supplier_remarks):
                remarks = supplier_remarks[index].strip().upper()

            if not supplier_id or not name:
                continue

            duplicate = CalibrationSupplierDetails.objects.filter(
                calibration_supplier_id=supplier_id,
                **supplier_filter,
            ).exists()

            if duplicate:
                messages.error(
                    request,
                    f"Supplier ID '{supplier_id}' already exists.",
                )
                try:

                    CreateLog(
                        request,
                        "ERROR",
                        f"Duplicate Calibration Supplier : {supplier_id}",
                    )

                except Exception as traceback:

                    CreateLog(request, "ERROR", str(traceback))

                return redirect("add_calibration_supplier")

            CalibrationSupplierDetails.objects.create(
                plant=plant,
                division=division,
                calibration_supplier_id=supplier_id,
                calibration_supplier_name=name,
                calibration_supplier_remarks=remarks,
            )

            try:

                CreateLog(
                    request,
                    "INFO",
                    f"Calibration Supplier Created : {name}",
                )

            except Exception as ex:

                CreateLog(request, "ERROR", str(ex))

        messages.success(
            request,
            "Calibration Supplier(s) added successfully.",
        )

        return redirect("add_calibration_supplier")

    calibration_suppliers = CalibrationSupplierDetails.objects.filter(
        **supplier_filter
    ).order_by("calibration_supplier_name")

    return render(
        request,
        "instrumentcalib/calibration_supplier.html",
        {
            "page_title": "Calibration Supplier Master",
            "calibration_suppliers": calibration_suppliers,
        },
    )


@login_required(login_url="signin")
def edit_calibration_supplier(request, calibration_supplier_id):
    """Edit Calibration Supplier."""

    if request.method != "POST":

        return JsonResponse(
            {"error": "Invalid request"},
            status=400,
        )

    employee = Employee.objects.get(employee_code=request.user)

    supplier = get_object_or_404(
        CalibrationSupplierDetails,
        id=calibration_supplier_id,
    )
    supplier_id = request.POST.get("calibration_supplier_id", "").strip().upper()

    supplier_name = (
        request.POST.get(
            "calibration_supplier_name",
            "",
        )
        .strip()
        .upper()
    )

    supplier_remarks = (
        request.POST.get(
            "calibration_supplier_remarks",
            "",
        )
        .strip()
        .upper()
    )
    if not supplier_id:
        return JsonResponse(
            {"error": "Supplier ID is required."},
            status=400,
        )
    if not supplier_name:

        return JsonResponse(
            {"error": "Calibration Supplier name is required."},
            status=400,
        )

    duplicate_id = (
        CalibrationSupplierDetails.objects.exclude(id=calibration_supplier_id)
        .filter(
            calibration_supplier_id=supplier_id,
            plant=employee.plant,
        )
        .exists()
    )

    if duplicate_id:
        return JsonResponse(
            {"error": "Supplier ID already exists."},
            status=400,
        )
    supplier.calibration_supplier_id = supplier_id
    supplier.calibration_supplier_name = supplier_name
    supplier.calibration_supplier_remarks = supplier_remarks

    supplier.save()

    try:

        CreateLog(
            request,
            "INFO",
            f"Calibration Supplier Updated : {supplier_name}",
        )

    except Exception as ex:

        CreateLog(request, "ERROR", str(ex))

    return JsonResponse({"success": True})


@login_required(login_url="signin")
def delete_calibration_supplier(request, calibration_supplier_id):
    """Delete Calibration Supplier."""

    if request.method != "POST":

        return JsonResponse(
            {"error": "Invalid request"},
            status=400,
        )

    supplier = get_object_or_404(
        CalibrationSupplierDetails,
        id=calibration_supplier_id,
    )

    supplier_name = supplier.calibration_supplier_name

    supplier.delete()

    try:

        CreateLog(
            request,
            "INFO",
            f"Calibration Supplier Deleted : {supplier_name}",
        )

    except Exception as ex:

        CreateLog(request, "ERROR", str(ex))

    return JsonResponse({"success": True})
