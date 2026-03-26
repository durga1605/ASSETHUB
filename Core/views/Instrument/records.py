import calendar
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from datetime import datetime, timedelta, date

from Core.utils.status import get_instrument_status
from Core.utils.createLog import CreateLog
from Core.views import plant
from ...models import (
    Instrument,
    CalibrationRecord,
    AssetLogs,
    CalibrationMasterDetail,
    InstrumentIssue,
    InstrumentRequest,
    LocationMaster,
    GaugeMaster,
    UserNameMaster,
    InstrumentMaster,
)
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Count
from django.contrib.auth.decorators import login_required
from django.db.models.functions import TruncMonth
from django.contrib.auth import logout
from django.db.models import OuterRef, Subquery, Q
from Accounts.models import Division, Employee, Plant
from dateutil.relativedelta import relativedelta
from collections import Counter
from django.utils.timezone import now

READ_ONLY_ROLES = ["1"]


@login_required(login_url="signin")
def instrument_list(request):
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

        instruments = []
        today = date.today()
        due_soon_limit = today + timedelta(days=10)

        for inst in Instrument.objects.filter(**instrument_filter):

            # ✅ TRUE latest calibration record
            last_record = (
                CalibrationRecord.objects.filter(instrument=inst, **instrument_filter)
                .order_by("-date", "-id")  # 🔥 IMPORTANT FIX
                .first()
            )

            # ❌ HIDE if latest status is FAIL or STO
            if last_record and last_record.status in ["FAIL", "STO"]:
                continue

            last_calibration_date = inst.calibration_date

            # Planned & Next calibration
            if inst.calibration_unit == "days":
                planned_calibration_date = last_calibration_date + timedelta(
                    days=inst.calibration_frequency
                )
                next_calibration_date = planned_calibration_date + timedelta(
                    days=inst.calibration_frequency
                )

            elif inst.calibration_unit == "months":
                planned_calibration_date = last_calibration_date + relativedelta(
                    months=inst.calibration_frequency
                )
                next_calibration_date = planned_calibration_date + relativedelta(
                    months=inst.calibration_frequency
                )

            elif inst.calibration_unit == "years":
                planned_calibration_date = last_calibration_date + relativedelta(
                    years=inst.calibration_frequency
                )
                next_calibration_date = planned_calibration_date + relativedelta(
                    years=inst.calibration_frequency
                )
            else:
                planned_calibration_date = None
                next_calibration_date = None

            actual_calibration_date = last_record.date if last_record else None

            if not planned_calibration_date:
                status = "NO PLAN"
            elif planned_calibration_date < today:
                status = "OVERDUE"
            elif today <= planned_calibration_date <= due_soon_limit:
                status = "DUE SOON"
            else:
                status = "SCHEDULED"

            if status in ["OVERDUE", "DUE SOON"]:
                actual_calibration_date = None

            inst.last_calibration_date = last_calibration_date
            inst.planned_calibration_date = planned_calibration_date
            inst.actual_calibration_date = actual_calibration_date
            inst.next_calibration_date_view = next_calibration_date
            inst.status = status
            gauge = GaugeMaster.objects.filter(
                gauge_name__iexact=inst.name, **instrument_filter
            ).first()
            inst.procedure_file = gauge.procedure_file if gauge else None

            instruments.append(
                {
                    "id": inst.id,
                    "instrument_id": inst.instrument_id,
                    "name": inst.name,
                    "instrument_description": inst.instrument_description,
                    "last_calibration_date": (
                        last_calibration_date.isoformat()
                        if last_calibration_date
                        else None
                    ),
                    "planned_calibration_date": (
                        planned_calibration_date.isoformat()
                        if planned_calibration_date
                        else None
                    ),
                    "calibration_frequency": inst.calibration_frequency,
                    "calibration_unit": inst.calibration_unit,
                    "status": status,
                    "location": inst.issued_location,
                    "procedure_file": (
                        gauge.procedure_file.url
                        if gauge and gauge.procedure_file
                        else None
                    ),
                }
            )
        user_role = str(employee.role.role_id).strip().lower()
        can_write = user_role != "1"
        return render(
            request,
            "instrumentcalib/instrument_list.html",
            {
                "instruments": instruments,
                "page_title": "Instrument Calibration",
                "can_write": can_write,
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to instrument_list")
        logout(request)
        return redirect("signin")


@login_required(login_url="signin")
def calibrated_parts(request):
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
        # 🔹 Latest calibration record per instrument (order by date + id for consistency)
        latest_record = CalibrationRecord.objects.filter(
            **instrument_filter, instrument=OuterRef("pk")
        ).order_by("-date", "-id")

        instruments = (
            Instrument.objects.annotate(
                last_record_id=Subquery(latest_record.values("id")[:1]),
                last_status=Subquery(latest_record.values("status")[:1]),
                last_date=Subquery(latest_record.values("date")[:1]),
                last_next_due=Subquery(
                    latest_record.values("next_calibration_date")[:1]
                ),
                last_by=Subquery(latest_record.values("calibrated_by")[:1]),
                last_location=Subquery(
                    latest_record.values("calibration_location")[:1]
                ),
                last_comments=Subquery(latest_record.values("comments")[:1]),
                last_certificate=Subquery(latest_record.values("certificate")[:1]),
                # 🔑 approval fields
                is_approved=Subquery(latest_record.values("is_approved")[:1]),
                approved_by=Subquery(latest_record.values("approved_by")[:1]),
                approved_at=Subquery(latest_record.values("approved_at")[:1]),
            )
            .filter(last_status__in=["PASS", "SERVICE"])
            .order_by("instrument_id")
        )

        return render(
            request,
            "instrumentcalib/completed_instruments.html",
            {"instruments": instruments},
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to calibrated_parts")
        logout(request)
        return redirect("signin")


@login_required(login_url="signin")
def sto_list(request):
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

        sto_records = CalibrationRecord.objects.filter(
            status="STO", **instrument_filter
        ).order_by("-date")
        return render(
            request,
            "instrumentcalib/sto_list.html",
            {
                "sto_records": sto_records,
                "page_title": "STO Instruments",
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


@login_required(login_url="signin")
def service_instrument_list(request):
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

        service_records = CalibrationRecord.objects.filter(
            status="SERVICE", **instrument_filter
        ).order_by("-date")
        return render(
            request,
            "instrumentcalib/service_list.html",
            {
                "service_records": service_records,
                "page_title": "STO Instruments",
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


@login_required(login_url="signin")
def rejection_list(request):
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

        # 🔥 Subquery to get latest calibration record per instrument
        latest_record = (
            CalibrationRecord.objects.filter(
                **instrument_filter, instrument=OuterRef("instrument")
            )
            .order_by("-date", "-id")
            .values("id")[:1]
        )

        # ✅ Only instruments whose LATEST record is FAIL
        rejected = (
            CalibrationRecord.objects.filter(
                **instrument_filter, id__in=Subquery(latest_record), status="FAIL"
            )
            .select_related("instrument")
            .order_by("-date")
        )

        return render(
            request,
            "instrumentcalib/rejection_list.html",
            {
                "rejected": rejected,
                "page_title": "Rejected Instruments",
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to rejection_list")
        logout(request)
        return redirect("signin")


@login_required(login_url="signin")
def service(request):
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
        # 🔥 Latest calibration record per instrument
        latest_record = CalibrationRecord.objects.filter(
            **instrument_filter, instrument=OuterRef("instrument")
        ).order_by("-date", "-id")

        service_records = (
            CalibrationRecord.objects.filter(status="SERVICE", **instrument_filter)
            .annotate(latest_status=Subquery(latest_record.values("status")[:1]))
            .filter(latest_status="SERVICE")
            .select_related("instrument")
            .order_by("-date")
        )

        # Enrich instrument data (same as before)
        for record in service_records:
            inst = record.instrument
            last_calibration_date = inst.calibration_date

            if inst.calibration_unit == "days":
                planned_calibration_date = last_calibration_date + timedelta(
                    days=inst.calibration_frequency
                )
                next_calibration_date = planned_calibration_date + timedelta(
                    days=inst.calibration_frequency
                )

            elif inst.calibration_unit == "months":
                planned_calibration_date = last_calibration_date + relativedelta(
                    months=inst.calibration_frequency
                )
                next_calibration_date = planned_calibration_date + relativedelta(
                    months=inst.calibration_frequency
                )

            elif inst.calibration_unit == "years":
                planned_calibration_date = last_calibration_date + relativedelta(
                    years=inst.calibration_frequency
                )
                next_calibration_date = planned_calibration_date + relativedelta(
                    years=inst.calibration_frequency
                )
            else:
                planned_calibration_date = None
                next_calibration_date = None

            record.last_calibration_date = last_calibration_date
            record.planned_calibration_date = planned_calibration_date
            record.actual_calibration_date = None
            record.next_calibration_date_view = next_calibration_date

        return render(
            request,
            "instrumentcalib/service_list.html",
            {
                "service_records": service_records,
                "page_title": "Instruments Under Service",
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to service_instrument_list")
        logout(request)
        return redirect("signin")
