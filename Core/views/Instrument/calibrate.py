"""Django views for instrument calibration management"""

from datetime import date

from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout

from Accounts.models import Division, Employee, Plant

from Core.utils.createLog import CreateLog
from ...models.extra import AssetLogs
from ...models.instruments import (
    Instrument,
    CalibrationRecord,
    CalibrationMasterDetail,
    LocationMaster,
    UserNameMaster,
    InstrumentMaster,
)

READ_ONLY_ROLES = ["1"]


@login_required(login_url="signin")
def calibrate_instrument(request, inst_id):
    """View for calibrating an instrument and recording the calibration details."""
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
        instrument = get_object_or_404(Instrument, id=inst_id)
        username = UserNameMaster.objects.filter(**instrument_filter).order_by(
            "username"
        )
        master = InstrumentMaster.objects.filter(**instrument_filter).order_by(
            "instrument_id"
        )

        today = date.today()

        if request.method == "POST":
            actual_date = request.POST.get("date")
            status = request.POST.get("status", "").upper()
            reaction_plan = request.POST.get("reaction_plan")
            certificate = request.FILES.get("certificate")
            if CalibrationRecord.objects.filter(
                instrument=instrument, date=actual_date
            ).exists():
                # Log validation error
                try:
                    CreateLog(
                        request,
                        "ERROR",
                        f"Duplicate calibration record:"
                        f"{instrument.instrument_id} on"
                        f"{actual_date}",
                    )
                except Exception as e:
                    CreateLog(request, "ERROR", str(e))
                messages.error(
                    request,
                    f"{instrument.instrument_id} is already calibrated on {actual_date}.",
                )
                return redirect("calibrate_instrument", inst_id=instrument.id)
            # ✅ FILE SIZE VALIDATION
            if certificate and certificate.size > 7 * 1024 * 1024:
                # Log validation error
                try:
                    CreateLog(
                        request,
                        "ERROR",
                        f"Certificate file size exceeded 7MB during calibration:"
                        f"{instrument.instrument_id}",
                    )
                except Exception as e:
                    CreateLog(request, "ERROR", str(e))
                messages.error(request, "Certificate file size must not exceed 7 MB.")
                return redirect("calibrate_instrument", inst_id=instrument.id)

            # ❌ FAIL WITHOUT REACTION PLAN — BLOCK SAVE
            if status == "FAIL" and not reaction_plan:
                messages.error(
                    request, "Reaction plan is required when status is FAIL."
                )
                return redirect("calibrate_instrument", inst_id=instrument.id)

            master_details = request.POST.getlist("master_details[]")
            plant = Plant.objects.get(code=plant_code)

            division = None
            if plant_code == "123":
                if not selected_division:
                    messages.error(request, "Please select a division.")
                    return redirect("select_plant")
                division = Division.objects.get(code=selected_division)
            for mid in master_details:
                try:
                    master_obj = InstrumentMaster.objects.get(instrument_id=mid)
                except InstrumentMaster.DoesNotExist:
                    continue

                # ❌ BLOCK IF DUE OR OVERDUE
                if master_obj.due_date <= today:
                    messages.error(
                        request,
                        f"Master Instrument {mid} is Due / Overdue. Calibration blocked.",
                    )
                    return redirect("calibrate_instrument", inst_id=instrument.id)

            # ✅ CREATE CALIBRATION RECORD
            calibration = CalibrationRecord.objects.create(
                instrument=instrument,
                plant=plant,
                division=division,
                calibrated_by=request.POST.get("calibrated_by", "").upper(),
                calibration_location=request.POST.get("location", "").upper(),
                status=status,
                reaction_plan=reaction_plan if status == "FAIL" else None,
                certificate=certificate,
                comments=request.POST.get("comments", "").upper(),
                date=actual_date,
            )

            # ✅ SAVE MULTIPLE MASTER DETAILS
            for detail in master_details:
                detail = detail.strip()
                if detail:
                    CalibrationMasterDetail.objects.create(
                        calibration=calibration, detail=detail
                    )

            # ✅ UPDATE INSTRUMENT DATE ONLY IF PASS
            if status == "PASS":
                instrument.calibration_date = actual_date
                instrument.save()

            # Log calibration record creation
            try:
                CreateLog(
                    request,
                    "INFO",
                    f"Calibration record created:"
                    f"case{instrument.instrument_id}"
                    f"- Status: {status}, Date: {actual_date}",
                )
            except Exception as e:
                CreateLog(request, "ERROR", str(e))

            return redirect("instrument_history", inst_id=instrument.id)

        return render(
            request,
            "instrumentcalib/calibrate_instrument.html",
            {
                "instrument": instrument,
                "locations": locations,
                "username": username,
                "master": master,
                "page_title": "Instrument Calibration",
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to calibrate_instrument")
    logout(request)
    return redirect("signin")


@login_required(login_url="signin")
def approve_calibration(request, record_id):
    """View to approve a calibration record and optionally convert FAIL to PASS."""
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        record = get_object_or_404(CalibrationRecord, id=record_id)

        record.is_approved = True
        record.approved_by = request.user.username
        record.approved_at = timezone.now()

        # Optional: if SERVICE, convert to PASS
        if record.status == "SERVICE":
            record.status = "PASS"

        record.save(
            update_fields=[
                "status",
                "is_approved",
                "approved_by",
                "approved_at",
            ]
        )

        # Log calibration approval
        try:
            CreateLog(
                request,
                "INFO",
                f"Calibration approved:"
                f"{record.instrument.instrument_id} - Status: {record.status}",
            )
        except Exception as e:
            CreateLog(request, "ERROR", str(e))

        # 🔥 Redirect back to same instrument history page
        return redirect(
            "instrument_calibration_history", instrument_id=record.instrument.id
        )

    AssetLogs.log(request, "2", "Unauthorized access to calibrated_parts")
    logout(request)
    return redirect("signin")


@login_required
def calibration_master_report(request):
    """View to generate a report of master instruments with their calibration status."""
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
        rows = []

        instruments = Instrument.objects.filter(**instrument_filter).prefetch_related(
            "calibrationrecord_set"
        )

        for inst in instruments:

            last_record = inst.calibrationrecord_set.order_by("-date").first()

            if last_record:
                status = last_record.status
                last_date = last_record.date
            else:
                status = "UPCOMING"
                last_date = inst.calibration_date

            # =========================
            # Hide next calibration for FAIL & STO
            # =========================

            if status in ["FAIL", "STO"]:
                next_date = None
            else:
                next_date = inst.next_calibration_date()

            rows.append(
                {
                    "instrument": inst,
                    "status": status,
                    "last_date": last_date,
                    "next_date": next_date,
                }
            )

        return render(
            request,
            "instrumentcalib/all_instruments_list.html",
            {"rows": rows},
        )

    AssetLogs.log(request, "2", "Unauthorized access to add_username")
    return redirect("signin")
