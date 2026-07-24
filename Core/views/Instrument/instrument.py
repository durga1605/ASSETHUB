"""Views for managing instruments, including adding, control and logging."""

from datetime import datetime

from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from Accounts.models import Division, Employee, Plant
from Core.utils.createLog import CreateLog

from ...models.extra import AssetLogs
from ...models.instruments import (CalibrationSupplierDetails, GaugeMaster,
                                   Instrument, InstrumentCalibrationSOP,
                                   InstrumentPartGauge, LocationMaster,
                                   ManufacturerDetails, ServiceProviderDetails)

READ_ONLY_ROLES = ["1"]
MAX_INSTRUMENT_FILE_SIZE = 7 * 1024 * 1024


def _collect_uploaded_files(request, *field_names):
    """Collect uploaded files from one or more form field names."""
    files = []
    for name in field_names:
        files.extend(request.FILES.getlist(name))
    return files


def _save_instrument_files(model_cls, instrument, files, label):
    """Persist uploaded files for an instrument-related model."""
    for uploaded in files:
        if not uploaded:
            continue
        if uploaded.size > MAX_INSTRUMENT_FILE_SIZE:
            raise ValueError(f"Each {label} file must not exceed 7 MB.")
        model_cls.objects.create(instrument=instrument, file=uploaded)


def _delete_instrument_files(model_cls, instrument, raw_ids):
    """Delete selected instrument-related files by id."""
    ids = [file_id for file_id in raw_ids if file_id]
    if not ids:
        return
    qs = model_cls.objects.filter(instrument=instrument, id__in=ids)
    for obj in qs:
        if obj.file:
            obj.file.delete(save=False)
        obj.delete()


@login_required(login_url="signin")
def add_instrument(request):
    """View to add new instruments, with validation for duplicates and file size"""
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
        manufacturers = ManufacturerDetails.objects.filter(
            **instrument_filter
        ).order_by("manufacturer_name")

        calibration_suppliers = CalibrationSupplierDetails.objects.filter(
            **instrument_filter
        ).order_by("calibration_supplier_name")

        service_providers = ServiceProviderDetails.objects.filter(
            **instrument_filter
        ).order_by("service_provider_name")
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
            if unit == "months" and frequency > 12:
                # Log validation error
                try:
                    CreateLog(
                        request,
                        "ERROR",
                        f"Calib freq validation failed: Months > 12 (value: {frequency})",
                    )
                except Exception as e:
                    CreateLog(request, "ERROR", str(e))
                messages.error(request, "For Months, maximum allowed frequency is 12.")
                return redirect("add_instrument")
            if unit == "years" and frequency > 1:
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
            manufacturer = get_object_or_404(
                ManufacturerDetails,
                id=request.POST.get("manufacturer"),
            )

            calibration_supplier = get_object_or_404(
                CalibrationSupplierDetails,
                id=request.POST.get("calibration_supplier"),
            )

            service_provider = get_object_or_404(
                ServiceProviderDetails,
                id=request.POST.get("service_provider"),
            )

            instrument = Instrument.objects.create(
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
                manufacturer=manufacturer,
                calibration_supplier=calibration_supplier,
                service_provider=service_provider,
            )

            try:
                _save_instrument_files(
                    InstrumentCalibrationSOP,
                    instrument,
                    _collect_uploaded_files(
                        request, "calibration_sop", "calibration_sop[]"
                    ),
                    "calibration SOP",
                )
                _save_instrument_files(
                    InstrumentPartGauge,
                    instrument,
                    _collect_uploaded_files(
                        request, "child_gauges", "child_gauges[]"
                    ),
                    "child gauge",
                )
            except ValueError as exc:
                instrument.delete()
                messages.error(request, str(exc))
                return redirect("add_instrument")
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
                "manufacturers": manufacturers,
                "calibration_suppliers": calibration_suppliers,
                "service_providers": service_providers,
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


@login_required(login_url="signin")
def edit_instrument(request, inst_id):
    """View to edit an existing instrument, with validation"""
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
        instrument = get_object_or_404(
            Instrument.objects.prefetch_related("calibration_sop", "part_gauges"),
            id=inst_id,
        )
        locations = LocationMaster.objects.filter(**instrument_filter).order_by(
            "location_name"
        )
        manufacturers = ManufacturerDetails.objects.filter(
            **instrument_filter
        ).order_by("manufacturer_name")

        calibration_suppliers = CalibrationSupplierDetails.objects.filter(
            **instrument_filter
        ).order_by("calibration_supplier_name")

        service_providers = ServiceProviderDetails.objects.filter(
            **instrument_filter
        ).order_by("service_provider_name")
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
            instrument.manufacturer = get_object_or_404(
                ManufacturerDetails,
                id=request.POST.get("manufacturer"),
            )

            instrument.calibration_supplier = get_object_or_404(
                CalibrationSupplierDetails,
                id=request.POST.get("calibration_supplier"),
            )

            instrument.service_provider = get_object_or_404(
                ServiceProviderDetails,
                id=request.POST.get("service_provider"),
            )
            instrument.save()

            try:
                _delete_instrument_files(
                    InstrumentCalibrationSOP,
                    instrument,
                    request.POST.getlist("delete_sop_ids"),
                )
                _delete_instrument_files(
                    InstrumentPartGauge,
                    instrument,
                    request.POST.getlist("delete_part_gauge_ids"),
                )
                _save_instrument_files(
                    InstrumentCalibrationSOP,
                    instrument,
                    _collect_uploaded_files(
                        request, "calibration_sop", "calibration_sop[]"
                    ),
                    "calibration SOP",
                )
                _save_instrument_files(
                    InstrumentPartGauge,
                    instrument,
                    _collect_uploaded_files(
                        request, "child_gauges", "child_gauges[]"
                    ),
                    "child gauge",
                )
            except ValueError as exc:
                messages.error(request, str(exc))
                return redirect("edit_instrument", inst_id=instrument.id)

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
                "manufacturers": manufacturers,
                "calibration_suppliers": calibration_suppliers,
                "service_providers": service_providers,
                "sop_files": instrument.calibration_sop.all(),
                "part_gauge_files": instrument.part_gauges.all(),
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to edit_instrument")
    logout(request)
    return redirect("signin")


@login_required(login_url="signin")
def delete_instrument(request, inst_id):
    """View to delete an instrument."""
    instrument = get_object_or_404(Instrument, id=inst_id)

    instrument_id = instrument.instrument_id
    instrument_name = instrument.name

    instrument.delete()

    try:
        CreateLog(
            request,
            "INFO",
            f"Instrument deleted: {instrument_id} - {instrument_name}",
        )
    except Exception as e:
        CreateLog(request, "ERROR", str(e))

    messages.success(request, "Instrument deleted successfully.")
    return redirect("instrument_list")


@login_required(login_url="signin")
def check_instrument_id(request):
    """AJAX view to check if an instrument ID already exists ."""
    employee = Employee.objects.get(employee_code=request.user)
    instrument_id = request.GET.get("instrument_id", "").strip()
    exists = Instrument.objects.filter(
        instrument_id=instrument_id, plant=employee.plant
    ).exists()
    return JsonResponse({"exists": exists})
