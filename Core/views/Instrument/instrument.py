from django.shortcuts import render, redirect, get_object_or_404
from datetime import datetime

from Core.utils.createLog import CreateLog
from ...models import (
    Instrument,
    AssetLogs,
    LocationMaster,
    GaugeMaster,
)
from django.contrib import messages
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from Accounts.models import Division, Employee, Plant


READ_ONLY_ROLES = ["1"]


@login_required(login_url="signin")
def add_instrument(request):
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role in ["2", "4b"]:
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
            plant_code = selected_plant
        else:
            plant_filter = {"plant": employee.plant}
            plant_code = employee.plant.code

        # ---------- Division Logic ----------
        if plant_code == "123":

            if user_role == "2":
                selected_division = request.session.get("selected_division")
            else:
                selected_division = employee.division.code

        else:
            selected_division = None

        instrument_filter = plant_filter.copy()

        if plant_code == "123" and selected_division:
            instrument_filter["division__code"] = selected_division
        locations = LocationMaster.objects.filter(**instrument_filter).order_by(
            "location_name"
        )
        gauges = GaugeMaster.objects.filter(**instrument_filter).order_by("gauge_name")

        if request.method == "POST":
            inst_id = request.POST.get("instrument_id")
            inst_des = request.POST.get("instrument_description")
            calibration_date = request.POST.get("calibration_date")
            purchase_date = request.POST.get("purchase_date")
            frequency = int(request.POST.get("frequency"))
            unit = request.POST.get("calibration_unit")
            # 🔒 BACKEND VALIDATION (FIXED)
            if unit == "days" and frequency > 365:
                # Log validation error
                try:
                    CreateLog(
                        request,
                        "ERROR",
                        f"Calibration frequency validation failed: Days > 365 (value: {frequency})",
                    )
                except Exception as e:
                    CreateLog(request, "ERROR", str(e))
                messages.error(request, "For Days, maximum allowed frequency is 365.")
                return redirect("add_instrument")
            elif unit == "months" and frequency > 12:
                # Log validation error
                try:
                    CreateLog(
                        request,
                        "ERROR",
                        f"Calibration frequency validation failed: Months > 12 (value: {frequency})",
                    )
                except Exception as e:
                    CreateLog(request, "ERROR", str(e))
                messages.error(request, "For Months, maximum allowed frequency is 12.")
                return redirect("add_instrument")
            elif unit == "years" and frequency > 1:
                # Log validation error
                try:
                    CreateLog(
                        request,
                        "ERROR",
                        f"Calibration frequency validation failed: Years > 1 (value: {frequency})",
                    )
                except Exception as e:
                    CreateLog(request, "ERROR", str(e))
                messages.error(request, "For Years, maximum allowed frequency is 1.")
                return redirect("add_instrument")

            calibration_date = datetime.strptime(calibration_date, "%Y-%m-%d").date()
            purchase_date = datetime.strptime(purchase_date, "%Y-%m-%d").date()
            if Instrument.objects.filter(
                instrument_id=inst_id, **instrument_filter
            ).exists():
                # Log duplicate error
                try:
                    CreateLog(
                        request,
                        "ERROR",
                        f"Duplicate instrument ID: {inst_id}",
                    )
                except Exception as e:
                    CreateLog(request, "ERROR", str(e))
                messages.error(request, "Instrument ID already exists!")
                return redirect("add_instrument")
            plant = Plant.objects.get(code=plant_code)

            division = None
            if plant_code == "123":
                if not selected_division:
                    messages.error(request, "Please select a division.")
                    return redirect("select_plant")
                division = Division.objects.get(code=selected_division)
            Instrument.objects.create(
                instrument_id=inst_id.upper(),
                instrument_description=inst_des.upper(),
                plant=plant,
                division=division,
                name=request.POST.get("name", "").upper(),
                part_number=request.POST.get("part_number", "").upper(),
                calibration_date=calibration_date,
                purchase_date=purchase_date,
                issued_location=request.POST.get("issued_location", "").upper(),
                calibration_frequency=frequency,
                calibration_unit=unit,
            )
            # Log instrument creation
            try:
                CreateLog(
                    request,
                    "INFO",
                    f"Instrument added: {inst_id.upper()} - {inst_des.upper()}",
                )
            except Exception as e:
                CreateLog(request, "ERROR", f"Error creating log: {str(e)}")
            messages.success(request, "Instrument added successfully!")
            return redirect("add_instrument")
        return render(
            request,
            "instrumentcalib/add_instrument.html",
            {
                "page_title": "Instrument Calibration",
                "locations": locations,
                "gauges": gauges,
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


@login_required(login_url="signin")
def edit_instrument(request, inst_id):
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role in ["2", "4b"]:
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
            plant_code = selected_plant
        else:
            plant_filter = {"plant": employee.plant}
            plant_code = employee.plant.code

        # ---------- Division Logic ----------
        if plant_code == "123":

            if user_role == "2":
                selected_division = request.session.get("selected_division")
            else:
                selected_division = employee.division.code

        else:
            selected_division = None

        instrument_filter = plant_filter.copy()

        if plant_code == "123" and selected_division:
            instrument_filter["division__code"] = selected_division
        instrument = get_object_or_404(Instrument, id=inst_id)
        locations = LocationMaster.objects.filter(**instrument_filter).order_by(
            "location_name"
        )

        if request.method == "POST":
            new_inst_id = request.POST.get("instrument_id")

            # 🔐 Prevent duplicate Instrument ID (except itself)
            if (
                Instrument.objects.filter(
                    instrument_id=new_inst_id, **instrument_filter
                )
                .exclude(id=instrument.id)
                .exists()
            ):
                # Log duplicate error
                try:
                    CreateLog(
                        request,
                        "ERROR",
                        f"Duplicate instrument ID during edit: {new_inst_id}",
                    )
                except Exception as e:
                    CreateLog(request, "ERROR", str(e))
                messages.error(request, "Instrument ID already exists!")
                return redirect("edit_instrument", inst_id=instrument.id)

            instrument.instrument_id = new_inst_id
            instrument.name = request.POST.get("name")
            instrument.instrument_description = request.POST.get(
                "instrument_description"
            )
            instrument.part_number = request.POST.get("part_number")
            instrument.purchase_date = request.POST.get("purchase_date")
            instrument.calibration_date = request.POST.get("calibration_date")
            instrument.calibration_frequency = request.POST.get("frequency")
            instrument.calibration_unit = request.POST.get("calibration_unit")
            instrument.issued_location = request.POST.get("issued_location")
            instrument.save()

            # Log instrument update
            try:
                CreateLog(
                    request,
                    "INFO",
                    f"Instrument updated: {new_inst_id} - {instrument.name}",
                )
            except Exception as e:
                CreateLog(request, "ERROR", str(e))
            messages.success(request, "Instrument updated successfully!")
            return redirect("instrument_list")

        return render(
            request,
            "instrumentcalib/edit_instrument.html",
            {
                "instrument": instrument,
                "locations": locations,
                "page_title": "Instrument Calibration",
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to edit_instrument")
        logout(request)
        return redirect("signin")


@login_required(login_url="signin")
def check_instrument_id(request):
    employee = Employee.objects.get(employee_code=request.user)
    instrument_id = request.GET.get("instrument_id", "").strip()
    exists = Instrument.objects.filter(
        instrument_id=instrument_id, plant=employee.plant
    ).exists()
    return JsonResponse({"exists": exists})
