import calendar
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from datetime import datetime, timedelta, date

from Core.utils.status import get_instrument_status
from Core.utils.createLog import CreateLog
from Core.views import plant
from ..models import (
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
from django.urls import reverse
from django.db.models import OuterRef, Subquery, Q
from Accounts.models import Division, Employee, Plant
from dateutil.relativedelta import relativedelta
import json
from collections import Counter
from django.utils.timezone import now

READ_ONLY_ROLES = ["1"]


# @login_required(login_url="signin")
# def upcoming_calibration(request):
#     user_role = Employee.objects.get(employee_code=request.user).role.role_id
#     if user_role in ["1", "2", "3a", "3b", "3c","4a","4b"]:
#         today = timezone.now().date()
#         next_30 = today + timedelta(days=30)

#         instruments = Instrument.objects.all()

#         upcoming = []
#         overdue = []

#         for inst in instruments:

#             # Always use the dynamically calculated date
#             next_date = inst.next_calibration_date()

#             # Skip missing values
#             if not next_date:
#                 continue

#             # Safety: ensure it's a date, not datetime
#             if hasattr(next_date, "date"):
#                 next_date = next_date.date()

#             # Categorize
#             if next_date < today:
#                 overdue.append({"instrument": inst, "next_date": next_date})
#             elif today <= next_date <= next_30:
#                 upcoming.append({"instrument": inst, "next_date": next_date})

#         context = {
#             "upcoming": upcoming,
#             "overdue": overdue,
#         }
#         return render(request, "instrumentcalib/upcoming_calib.html", context)
#     else:
#         AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
#         logout(request)
#         return redirect("signin")


@login_required(login_url="signin")
def calibrate_instrument(request, inst_id):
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
                        f"Duplicate calibration record: {instrument.instrument_id} on {actual_date}",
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
                        f"Certificate file size exceeded 7MB during calibration: {instrument.instrument_id}",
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
                    f"Calibration record created: {instrument.instrument_id} - Status: {status}, Date: {actual_date}",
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
    else:
        AssetLogs.log(request, "2", "Unauthorized access to calibrate_instrument")
        logout(request)
        return redirect("signin")


@login_required(login_url="signin")
def instrument_history(request, inst_id):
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
        history = (
            instrument.calibrationrecord_set.all()
            .filter(**instrument_filter)
            .order_by("-date")
            .prefetch_related("master_details_list")
        )

        return render(
            request,
            "instrumentcalib/history.html",
            {
                "instrument": instrument,
                "history": history,
                "page_title": "Instrument Calibration",
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


@login_required(login_url="signin")
def calibration_dashboard(request):
    employee = Employee.objects.get(employee_code=request.user)
    selected_plant = request.session.get("selected_plant")

    user_role = Employee.objects.get(employee_code=request.user).role.role_id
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
        today = timezone.now().date()
        year = int(request.GET.get("year", today.year))
        month = int(request.GET.get("month", today.month))

        instruments = Instrument.objects.filter(**instrument_filter)

        # =====================================================
        # TOTAL (UNIQUE INSTRUMENT IDS)
        # =====================================================
        total_instruments = (
            Instrument.objects.filter(**instrument_filter)
            .values("instrument_id")
            .distinct()
            .count()
        )

        # =====================================================
        # LATEST STATUS PER INSTRUMENT (BLOCK FAIL / STO)
        # =====================================================
        latest_records = (
            CalibrationRecord.objects.filter(**instrument_filter)
            .order_by("instrument", "-date")
            .distinct("instrument")
        )
        fail_count = latest_records.filter(status="FAIL").count()
        sto_count = latest_records.filter(status="STO").count()
        service_count = latest_records.filter(status="SERVICE").count()

        blocked_instruments = set(
            latest_records.filter(status__in=["FAIL", "STO"]).values_list(
                "instrument_id", flat=True
            )
        )

        # =====================================================
        # KPI COUNTS
        # =====================================================
        due_soon = overdue = scheduled = pending = 0

        for inst in Instrument.objects.filter(**instrument_filter):
            status, planned = get_instrument_status(inst, today)

            if status == "BLOCKED":
                continue

            if status == "OVERDUE":
                overdue += 1
            elif status == "DUE SOON":
                due_soon += 1
            elif status == "SCHEDULED":
                scheduled += 1
            else:
                pending += 1

        # =====================================================
        # COMPLETED (PASS + REWORK)
        # =====================================================
        latest = CalibrationRecord.objects.filter(
            instrument=OuterRef("pk"), **instrument_filter
        ).order_by("-date", "-id")
        completed = CalibrationRecord.objects.filter(
            status__in=["PASS", "SERVICE"],
            date__year=year,
            **instrument_filter,
        ).count()

        # =====================================================
        # APPROVED COUNT (QA APPROVED)
        # =====================================================
        approved = CalibrationRecord.objects.filter(
            is_approved=True, **instrument_filter
        ).count()

        # =====================================================
        # DONUT (CURRENT MONTH RESULT)
        # =====================================================
        donut_qs = (
            CalibrationRecord.objects.filter(
                date__year=year,
                date__month=month,
                **instrument_filter,
            )
            .values("status")
            .annotate(total=Count("id"))
        )

        donut = {d["status"]: d["total"] for d in donut_qs}

        # =====================================================
        # ROLLING 12 MONTH RANGE (Feb25 → Jan26 style)
        # =====================================================
        end_date = today.replace(day=1)
        start_date = end_date - relativedelta(months=11)

        # Generate last 12 months list
        month_list = []
        current = start_date
        while current <= end_date:
            month_list.append(current)
            current += relativedelta(months=1)

        # Labels like: Feb25, Mar25, ..., Jan26
        months_12 = [
            f"{calendar.month_abbr[m.month]}{str(m.year)[-2:]}" for m in month_list
        ]

        scheduled_counter = Counter()

        for inst in Instrument.objects.filter(**instrument_filter):
            last_record = inst.calibrationrecord_set.order_by("-date").first()
            if last_record:
                last_date = last_record.date
                status = last_record.status
            else:
                last_date = inst.calibration_date
                status = None

            if not last_date:
                continue

            if status in ["FAIL", "STO"]:
                continue

            if inst.calibration_unit == "days":
                scheduled_date = last_date + timedelta(days=inst.calibration_frequency)
            elif inst.calibration_unit == "months":
                scheduled_date = last_date + relativedelta(
                    months=inst.calibration_frequency
                )
            elif inst.calibration_unit == "years":
                scheduled_date = last_date + relativedelta(
                    years=inst.calibration_frequency
                )
            else:
                continue

            if scheduled_date.year != year:
                continue

            scheduled_counter[scheduled_date.month] += 1

        scheduled_series = [scheduled_counter.get(i, 0) for i in range(1, 13)]
        scheduled_12_counter = Counter()

        for inst in Instrument.objects.filter(**instrument_filter):
            last_record = inst.calibrationrecord_set.order_by("-date").first()
            if last_record:
                last_date = last_record.date
                status = last_record.status
            else:
                last_date = inst.calibration_date
                status = None

            if not last_date:
                continue

            if status in ["FAIL", "STO"]:
                continue

            if inst.calibration_unit == "days":
                scheduled_date = last_date + timedelta(days=inst.calibration_frequency)
            elif inst.calibration_unit == "months":
                scheduled_date = last_date + relativedelta(
                    months=inst.calibration_frequency
                )
            elif inst.calibration_unit == "years":
                scheduled_date = last_date + relativedelta(
                    years=inst.calibration_frequency
                )
            else:
                continue

            if start_date <= scheduled_date.replace(day=1) <= end_date:
                key = (scheduled_date.year, scheduled_date.month)
                scheduled_12_counter[key] += 1

        scheduled_12_series = [
            scheduled_12_counter.get((m.year, m.month), 0) for m in month_list
        ]

        # =====================================================
        # BAR 2 — MONTH-WISE COMPLETED (PASS + REWORK)
        # =====================================================
        completed_qs = (
            CalibrationRecord.objects.filter(
                status__in=["PASS", "SERVICE"],
                date__gte=start_date,
                date__lte=end_date + relativedelta(months=1),
                **instrument_filter,
            )
            .annotate(m=TruncMonth("date"))
            .values("m")
            .annotate(total=Count("id"))
        )

        completed_map = {(q["m"].year, q["m"].month): q["total"] for q in completed_qs}

        completed_12_series = [
            completed_map.get((m.year, m.month), 0) for m in month_list
        ]

        # =====================================================
        # MONTH LABELS (JAN → DEC)
        # =====================================================
        months = [f"{calendar.month_abbr[i]}{str(year)[-2:]}" for i in range(1, 13)]

        # =====================================================
        # GAUGE-WISE INSTRUMENT COUNT (CORRECT)
        # =====================================================
        gauge_qs = (
            Instrument.objects.exclude(name__isnull=True)
            .filter(**instrument_filter)
            .exclude(name__exact="")
            .values("name")  # ANG-ANGLE GUAGE
            .annotate(total=Count("id"))  # COUNT INSTRUMENTS
            .order_by("name")
        )

        gauge_donut = [{"name": g["name"], "y": g["total"]} for g in gauge_qs]

        # =====================================================
        # LOCATION-WISE INSTRUMENT COUNT
        # =====================================================
        location_qs = (
            Instrument.objects.exclude(issued_location__isnull=True)
            .filter(**instrument_filter)
            .exclude(issued_location__exact="")
            .exclude(part_number__isnull=True)
            .exclude(part_number__exact="")
            .values("issued_location", "part_number")
            .annotate(total=Count("id"))
            .order_by("part_number", "issued_location")
        )
        location_donut = [
            {
                "name": l["issued_location"],  # slice name
                "y": l["total"],  # count
                "part_no": l["part_number"],  # filter key
            }
            for l in location_qs
        ]
        # =====================================================
        # CURRENT MONTH KPI COUNTS (FOR BAR CHART ONLY)
        # =====================================================
        cm_due_soon = cm_overdue = cm_scheduled = cm_pending = 0

        for inst in Instrument.objects.filter(**instrument_filter):
            status, planned = get_instrument_status(inst, today)

            if status == "BLOCKED" or not planned:
                continue

            if planned.year != year or planned.month != month:
                continue

            if status == "OVERDUE":
                cm_overdue += 1
            elif status == "DUE SOON":
                cm_due_soon += 1
            elif status == "SCHEDULED":
                cm_scheduled += 1
            else:
                cm_pending += 1

        # Completed & Approved for current month
        cm_completed = CalibrationRecord.objects.filter(
            status__in=["PASS", "SERVICE"],
            date__year=year,
            date__month=month,
            **instrument_filter,
        ).count()

        cm_approved = CalibrationRecord.objects.filter(
            is_approved=True,
            date__year=year,
            date__month=month,
            **instrument_filter,
        ).count()

        # =====================================================
        # CURRENT MONTH STATUS BAR
        # =====================================================
        current_status_labels = [
            "Due Soon",
            "Over Due",
            "Scheduled",
            "Pending",
            "Completed",
            "Approved",
        ]

        current_status_values = [
            cm_due_soon,
            cm_overdue,
            cm_scheduled,
            cm_pending,
            cm_completed,
            cm_approved,
        ]

        # =====================================================
        # CONTEXT
        # =====================================================
        context = {
            "total_instruments": total_instruments,
            "due_soon": due_soon,
            "overdue": overdue,
            "scheduled": scheduled,
            "pending": pending,
            "completed": completed,
            "approved": approved,
            "donut": donut,
            "months": months,
            "scheduled_series": scheduled_series,
            "months_12": months_12,
            "scheduled_12_series": scheduled_12_series,
            "completed_12_series": completed_12_series,
            "gauge_donut": gauge_donut,
            "location_donut": location_donut,
            "current_status_labels": current_status_labels,
            "current_status_values": current_status_values,
            "year": year,
            "month": month,
            "fail_count": fail_count,
            "sto_count": sto_count,
            "service_count": service_count,
            "cm_due_soon": cm_due_soon,
            "cm_overdue": cm_overdue,
            "cm_scheduled": cm_scheduled,
            "cm_pending": cm_pending,
            "cm_completed": cm_completed,
            "cm_approved": cm_approved,
            "page_title": "Calibration Dashboard",
        }

        context["calib_dashboard_json"] = json.dumps(
            {
                "scheduled_series": scheduled_series,
                "months": months,
                "months_12": months_12,
                "scheduled_12_series": scheduled_12_series,
                "completed_12_series": completed_12_series,
                "current_status_labels": current_status_labels,
                "cm_due_soon": cm_due_soon,
                "cm_overdue": cm_overdue,
                "cm_scheduled": cm_scheduled,
                "cm_pending": cm_pending,
                "cm_completed": cm_completed,
                "cm_approved": cm_approved,
                "gauge_donut": gauge_donut,
                "location_donut": location_donut,
                "donut": donut,
                "year": year,
                "instrument_list_url": reverse("instrument_list"),
            }
        )

        return render(
            request,
            "instrumentcalib/calib_dashboard.html",
            context,
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to calibration_dashboard")
        logout(request)
        return redirect("signin")


@login_required(login_url="signin")
def approve_calibration(request, record_id):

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
                f"Calibration approved: {record.instrument.instrument_id} - Status: {record.status}",
            )
        except Exception as e:
            CreateLog(request, "ERROR", str(e))

        # 🔥 Redirect back to same instrument history page
        return redirect(
            "instrument_calibration_history", instrument_id=record.instrument.id
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to calibrated_parts")
        logout(request)
        return redirect("signin")


@login_required(login_url="signin")
def instrument_calibration_history(request, instrument_id):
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
        records = (
            CalibrationRecord.objects.select_related("instrument")
            .filter(instrument_id=instrument_id, **instrument_filter)
            .order_by("-date", "-id")
        )

        instrument = Instrument.objects.get(id=instrument_id)

        return render(
            request,
            "instrumentcalib/calibration_approve_history.html",
            {
                "records": records,
                "instrument": instrument,
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to add_username")
        return redirect("signin")


@login_required
def calibration_master_report(request):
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
    else:
        AssetLogs.log(request, "2", "Unauthorized access to add_username")
        return redirect("signin")


@login_required(login_url="signin")
def instrument_request(request):
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:

        # ---------- Plant Logic ----------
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

        # ✅ UNIQUE INSTRUMENT NAMES (IMPORTANT)
        instruments = (
            Instrument.objects.filter(**instrument_filter)
            .order_by("name")  # required for distinct
            .distinct("name")  # PostgreSQL only
        )

        locations = LocationMaster.objects.filter(**instrument_filter)
        plant = Plant.objects.get(code=plant_code)

        division = None
        if plant_code == "123":
            division = Division.objects.get(code=selected_division)

        # ---------- POST ----------
        if request.method == "POST":
            instrument_id = request.POST.get("instrument")
            location = request.POST.get("location")
            machine = request.POST.get("machine_name")

            if not instrument_id:
                # Log validation error
                try:
                    CreateLog(
                        request,
                        "ERROR",
                        "No instrument selected during request",
                    )
                except Exception as e:
                    CreateLog(request, "ERROR", str(e))
                messages.error(request, "Please select an instrument")
                return redirect("instrument_request")

            try:
                instrument = Instrument.objects.get(id=instrument_id)
            except Instrument.DoesNotExist:
                # Log error
                try:
                    CreateLog(
                        request,
                        "ERROR",
                        f"Invalid instrument selected: {instrument_id}",
                    )
                except Exception as e:
                    CreateLog(request, "ERROR", str(e))
                messages.error(request, "Invalid instrument selected")
                return redirect("instrument_request")

            InstrumentRequest.objects.create(
                plant=plant,
                division=division,
                instrument=instrument,
                requested_by=f"{request.user.username} - {request.user.first_name}",
                location=location.upper(),
                machine_name=machine.upper(),
            )

            # Log instrument request creation
            try:
                CreateLog(
                    request,
                    "INFO",
                    f"Instrument requested: {instrument.instrument_id} - By: {request.user.username}",
                )
            except Exception as e:
                CreateLog(request, "ERROR", str(e))

            messages.success(request, "Instrument requested successfully!")
            return redirect("instrument_request")

        # ---------- GET ----------
        requests = (
            InstrumentRequest.objects.filter(**instrument_filter)
            .select_related("instrument")
            .order_by("-created_at")
        )

        return render(
            request,
            "instrumentcalib/request_instrument.html",
            {
                "instruments": instruments,
                "locations": locations,
                "requests": requests,
                "now": now(),
            },
        )

    else:
        AssetLogs.log(request, "2", "Unauthorized access to add_username")
        return redirect("signin")


@login_required(login_url="signin")
def issue_instrument(request):
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:

        # ---------- Plant Logic ----------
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
        # 🔹 Only show REQUESTED items
        requests = (
            InstrumentRequest.objects.filter(**instrument_filter)
            .select_related("instrument")
            .order_by("-created_at")
        )

        return render(
            request,
            "instrumentcalib/issue_page.html",
            {
                "requests": requests,
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to add_username")
        return redirect("signin")


@login_required(login_url="signin")
def process_issue(request):
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:

        # ---------- Plant Logic ----------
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
        if request.method == "POST":
            request_id = request.POST.get("request_id")
            instrument_id = request.POST.get("instrument_id")

            req = InstrumentRequest.objects.filter(**instrument_filter).get(
                id=request_id
            )
            instrument = Instrument.objects.filter(**instrument_filter).get(
                id=instrument_id
            )
            plant = Plant.objects.get(code=plant_code)

            division = None
            if plant_code == "123":
                division = Division.objects.get(code=selected_division)
            last_record = instrument.calibrationrecord_set.order_by("-date").first()
            InstrumentIssue.objects.create(
                plant=plant,
                division=division,
                request=req,
                instrument=instrument,
                issued_by=str(request.user.first_name),
                instrument_description=instrument.instrument_description,
                calibration_due_date=instrument.next_calibration_date(),
                last_calibration_date=last_record.date if last_record else None,
                certificate=last_record.certificate if last_record else None,
                part_no=instrument.part_number,
            )
            instrument.is_issued = True
            instrument.current_location = req.location

            # Log instrument save before .save()
            try:
                CreateLog(
                    request,
                    "INFO",
                    f"Instrument updated (issued): {instrument.instrument_id}",
                )
            except Exception as e:
                CreateLog(request, "ERROR", str(e))

            instrument.save()
            req.status = "ISSUED"
            req.save()

            # Log instrument issue
            try:
                CreateLog(
                    request,
                    "INFO",
                    f"Instrument issued: {instrument.instrument_id} - Issued by: {request.user}",
                )
            except Exception as e:
                CreateLog(request, "ERROR", str(e))

            messages.success(request, "Instrument issued successfully!")
            return redirect("issue_instrument")
        return redirect("issue_instrument")

    else:
        AssetLogs.log(request, "2", "Unauthorized access to add_username")
        return redirect("signin")


def get_instruments(request):
    name = request.GET.get("name")

    instruments = Instrument.objects.filter(name=name, is_issued=False)

    data = []
    for i in instruments:
        last_record = i.calibrationrecord_set.order_by("-date").first()

        data.append(
            {
                "id": i.id,
                "instrument_id": i.instrument_id,
                "desc": i.instrument_description,
                # ✅ Correct fields
                "due": (
                    i.next_calibration_date().strftime("%Y-%m-%d")
                    if i.next_calibration_date()
                    else ""
                ),
                "last": last_record.date.strftime("%Y-%m-%d") if last_record else "",
                "cert": (
                    last_record.certificate.url
                    if last_record and last_record.certificate
                    else ""
                ),
                "part": i.part_number,
            }
        )

    return JsonResponse(data, safe=False)


@login_required(login_url="signin")
def issue_detail(request, request_id):
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:

        # ---------- Plant Logic ----------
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

        req = InstrumentRequest.objects.select_related("instrument").get(id=request_id)

        issued_instruments = InstrumentIssue.objects.filter(
            return_date__isnull=True
        ).values_list("instrument_id", flat=True)

        instruments = Instrument.objects.filter(
            **instrument_filter, name=req.instrument.name
        ).exclude(id__in=issued_instruments)

        return render(
            request,
            "instrumentcalib/issues_detail.html",
            {
                "req": req,
                "instruments": instruments,
                "now": timezone.now(),
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to add_username")
        return redirect("signin")


@login_required(login_url="signin")
def receive_instrument(request, request_id):

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:

        # ---------- Plant Logic ----------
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

        # ✅ CORRECT: Get issue by request_id
        issue = InstrumentIssue.objects.filter(
            request_id=request_id, **instrument_filter
        ).first()

        if not issue:
            # Log error
            try:
                CreateLog(
                    request,
                    "ERROR",
                    f"No issue record found for request_id: {request_id}",
                )
            except Exception as e:
                CreateLog(request, "ERROR", str(e))
            messages.error(request, "No issue record found!")
            return redirect("issue_instrument")

        # ❌ If not returned yet → cannot receive
        if not issue.return_date:
            messages.warning(request, "Instrument not yet returned by user!")
            return redirect("issue_instrument")

        # ❌ Prevent duplicate receive
        if issue.received_date:
            messages.warning(request, "Already received!")
            return redirect("issue_instrument")

        instrument = issue.instrument

        # ✅ SAVE RECEIVE DETAILS
        issue.received_date = timezone.now()
        issue.received_by = request.user  # 🔥 important
        issue.status = "RECEIVED"
        issue.save()

        # ✅ Update instrument status
        instrument.is_issued = False
        instrument.current_location = "STORE"

        # Log instrument receive
        try:
            CreateLog(
                request,
                "INFO",
                f"Instrument received: {instrument.instrument_id}",
            )
        except Exception:
            CreateLog(
                request,
                "ERROR",
                f"Error creating log for receiving instrument: {instrument.instrument_id}",
            )

        instrument.save()

        # ✅ Update request status
        issue.request.status = "COMPLETED"
        issue.request.save()

        messages.success(request, "Instrument received successfully!")

        return redirect("issue_instrument")

    else:
        AssetLogs.log(request, "2", "Unauthorized access to add_username")
        return redirect("signin")


@login_required(login_url="signin")
def return_instrument(request, request_id):

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    # ---------- Plant Logic (same as issue view) ----------
    if user_role in ["2", "4b"]:
        if not selected_plant:
            return redirect("select_plant")
        plant_code = selected_plant
    else:
        plant_code = employee.plant.code

    try:
        req = InstrumentRequest.objects.get(id=request_id)
    except InstrumentRequest.DoesNotExist:
        # Log error
        try:
            CreateLog(
                request,
                "ERROR",
                f"Request not found: {request_id}",
            )
        except Exception as e:
            CreateLog(request, "ERROR", str(e))
        messages.error(request, "Request not found")
        return redirect("instrument_request")

    # ✅ Plant validation
    if req.plant.code != plant_code:
        # Log error
        try:
            CreateLog(
                request,
                "ERROR",
                f"Unauthorized plant access attempt: Request ID {request_id}, Plant: {req.plant.code}",
            )
        except Exception as e:
            CreateLog(request, "ERROR", str(e))
        messages.error(request, "Unauthorized plant access")
        return redirect("instrument_request")

    # ❌ No division check here

    # ✅ Status validation
    if req.status != "ISSUED":
        # Log error
        try:
            CreateLog(
                request,
                "ERROR",
                f"Invalid return action: Request ID {request_id}, Current status: {req.status}",
            )
        except Exception as e:
            CreateLog(request, "ERROR", str(e))
        messages.error(request, "Invalid return action")
        return redirect("instrument_request")

    # ✅ Update return details
    req.status = "RETURNED"
    req.returned_by = employee
    req.returned_at = timezone.now()
    req.save()
    issue = InstrumentIssue.objects.filter(request_id=request_id).first()

    if issue:
        issue.return_date = timezone.now()
        issue.returned_by = request.user.first_name
        issue.status = "RETURNED"
        issue.save()
    messages.success(
        request, "Instrument returned successfully. Waiting for store receive."
    )
    return redirect("instrument_request")


@login_required(login_url="signin")
def instrument_tracking_history(request, instrument_id):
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

        history = (
            InstrumentIssue.objects.filter(**instrument_filter)
            .select_related("request")
            .order_by("-issue_date")
        )

        return render(
            request,
            "instrumentcalib/tracking_history.html",
            {"history": history},
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to add_username")
        return redirect("signin")


@login_required(login_url="signin")
def instrument_tracking(request):
    """Instrument tracking page with left panel list and right panel detail view."""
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

        # Division Logic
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

        # Get search query
        search_query = request.GET.get("search", "")

        # Get all InstrumentIssues with related data
        if search_query:
            issues = (
                InstrumentIssue.objects.filter(**instrument_filter)
                .select_related("request", "instrument")
                .filter(
                    Q(instrument__instrument_id__icontains=search_query)
                    | Q(request__requested_by__icontains=search_query)
                )
                .order_by("-issue_date")
            )
        else:
            issues = (
                InstrumentIssue.objects.filter(**instrument_filter)
                .select_related("request", "instrument")
                .order_by("-issue_date")
            )

        # Get selected issue from query params
        selected_id = request.GET.get("selected")
        selected_issue = None

        if selected_id:
            selected_issue = (
                InstrumentIssue.objects.filter(**instrument_filter, id=selected_id)
                .select_related("request", "instrument")
                .first()
            )

        return render(
            request,
            "instrumentcalib/instrument_tracking_dashboard.html",
            {
                "issues": issues,
                "selected_issue": selected_issue,
                "search_query": search_query,
                "page_title": "Instrument Tracking",
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to instrument_tracking")
        logout(request)
        return redirect("signin")
