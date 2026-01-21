import calendar
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from datetime import datetime, timedelta, date
from ..models import (
    Instrument,
    CalibrationRecord,
    AssetLogs,
    CalibrationMasterDetail,
    CalibrationMasterFile,
)
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Count
from django.contrib.auth.decorators import login_required
from django.db.models.functions import TruncMonth
from django.contrib.auth import logout
from django.db.models import OuterRef, Subquery
from Accounts.models import Employee
from dateutil.relativedelta import relativedelta
from collections import Counter


@login_required(login_url="signin")
def instrument_list(request):
    user_role = Employee.objects.get(employee_code=request.user).role.role_id

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c"]:

        instruments = []
        today = date.today()
        due_soon_limit = today + timedelta(days=10)

        for inst in Instrument.objects.all():

            # ✅ TRUE latest calibration record
            last_record = (
                CalibrationRecord.objects.filter(instrument=inst)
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

            instruments.append(inst)

        return render(
            request,
            "instrumentcalib/instrument_list.html",
            {
                "instruments": instruments,
                "page_title": "Instrument Calibration",
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to instrument_list")
        logout(request)
        return redirect("signin")


@login_required(login_url="signin")
def add_instrument(request):
    user_role = Employee.objects.get(employee_code=request.user).role.role_id

    if user_role not in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c"]:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")

    if request.method == "POST":

        inst_id = request.POST.get("instrument_id")
        calibration_date = request.POST.get("calibration_date")
        purchase_date = request.POST.get("purchase_date")

        frequency = int(request.POST.get("frequency"))
        unit = request.POST.get("calibration_unit")

        # 🔒 BACKEND VALIDATION (FIXED)
        if unit == "days" and frequency > 365:
            messages.error(request, "For Days, maximum allowed frequency is 365.")
            return redirect("add_instrument")

        elif unit == "months" and frequency > 12:
            messages.error(request, "For Months, maximum allowed frequency is 12.")
            return redirect("add_instrument")

        elif unit == "years" and frequency > 1:
            messages.error(request, "For Years, maximum allowed frequency is 1.")
            return redirect("add_instrument")

        calibration_date = datetime.strptime(calibration_date, "%Y-%m-%d").date()
        purchase_date = datetime.strptime(purchase_date, "%Y-%m-%d").date()

        if Instrument.objects.filter(instrument_id=inst_id).exists():
            messages.error(request, "Instrument ID already exists!")
            return redirect("add_instrument")

        Instrument.objects.create(
            instrument_id=inst_id.upper(),
            name=request.POST.get("name", "").upper(),
            part_number=request.POST.get("part_number", "").upper(),
            calibration_date=calibration_date,
            purchase_date=purchase_date,
            issued_location=request.POST.get("issued_location", "").upper(),
            calibration_frequency=frequency,
            calibration_unit=unit,
        )

        messages.success(request, "Instrument added successfully!")
        return redirect("instrument_list")

    return render(
        request,
        "instrumentcalib/add_instrument.html",
        {"page_title": "Instrument Calibration"},
    )


@login_required(login_url="signin")
def edit_instrument(request, inst_id):
    user_role = Employee.objects.get(employee_code=request.user).role.role_id

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c"]:
        instrument = get_object_or_404(Instrument, id=inst_id)

        if request.method == "POST":
            new_inst_id = request.POST.get("instrument_id")

            # 🔐 Prevent duplicate Instrument ID (except itself)
            if (
                Instrument.objects.filter(instrument_id=new_inst_id)
                .exclude(id=instrument.id)
                .exists()
            ):
                messages.error(request, "Instrument ID already exists!")
                return redirect("edit_instrument", inst_id=instrument.id)

            instrument.instrument_id = new_inst_id
            instrument.name = request.POST.get("name")
            instrument.part_number = request.POST.get("part_number")
            instrument.purchase_date = request.POST.get("purchase_date")
            instrument.calibration_date = request.POST.get("calibration_date")
            instrument.calibration_frequency = request.POST.get("frequency")
            instrument.calibration_unit = request.POST.get("calibration_unit")
            instrument.issued_location = request.POST.get("issued_location")
            instrument.save()

            messages.success(request, "Instrument updated successfully!")
            return redirect("instrument_list")

        return render(
            request,
            "instrumentcalib/edit_instrument.html",
            {
                "instrument": instrument,
                "page_title": "Instrument Calibration",
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to edit_instrument")
        logout(request)
        return redirect("signin")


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
    user_role = Employee.objects.get(employee_code=request.user).role.role_id

    if user_role not in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c"]:
        AssetLogs.log(request, "2", "Unauthorized access to calibrate_instrument")
        logout(request)
        return redirect("signin")

    instrument = get_object_or_404(Instrument, id=inst_id)

    if request.method == "POST":
        actual_date = request.POST.get("date")
        certificate = request.FILES.get("certificate")
        if certificate:
            if certificate.size > 7 * 1024 * 1024:
                messages.error(request, "Certificate file size must not exceed 7 MB.")
                return redirect("calibrate_instrument", inst_id=instrument.id)
        calibration = CalibrationRecord.objects.create(
            instrument=instrument,
            calibrated_by=request.POST.get("calibrated_by", "").upper(),
            calibration_location=request.POST.get("location", "").upper(),
            status=request.POST.get("status", "").upper(),
            certificate=certificate,
            comments=request.POST.get("comments", "").upper(),
            date=actual_date,
        )

        # ✅ SAVE MULTIPLE MASTER DETAILS
        master_details = request.POST.getlist("master_details[]")

        for detail in master_details:
            detail = detail.strip()
            if detail:
                CalibrationMasterDetail.objects.create(
                    calibration=calibration, detail=detail
                )
        print(master_details)
        # ✅ UPDATE INSTRUMENT DATE ONLY IF PASS
        if calibration.status == "PASS":
            instrument.calibration_date = calibration.date
            instrument.save()

        return redirect("instrument_history", inst_id=instrument.id)

    return render(
        request,
        "instrumentcalib/calibrate_instrument.html",
        {
            "instrument": instrument,
            "page_title": "Instrument Calibration",
        },
    )


@login_required(login_url="signin")
def instrument_history(request, inst_id):
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c"]:
        instrument = get_object_or_404(Instrument, id=inst_id)
        history = (
            instrument.calibrationrecord_set.all()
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
def rejection_list(request):
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c"]:
        rejected = CalibrationRecord.objects.filter(status="FAIL").order_by("-date")
        return render(
            request,
            "instrumentcalib/rejection_list.html",
            {"rejected": rejected, "page_title": "Instrument Calibration"},
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


@login_required(login_url="signin")
def check_instrument_id(request):
    instrument_id = request.GET.get("instrument_id", "").strip()
    exists = Instrument.objects.filter(instrument_id=instrument_id).exists()
    return JsonResponse({"exists": exists})


@login_required(login_url="signin")
def calibration_dashboard(request):

    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c"]:

        today = timezone.now().date()
        year = int(request.GET.get("year", today.year))
        month = int(request.GET.get("month", today.month))

        instruments = Instrument.objects.all()

        # =====================================================
        # TOTAL (UNIQUE INSTRUMENT IDS)
        # =====================================================
        total_instruments = (
            Instrument.objects.values("instrument_id").distinct().count()
        )

        # =====================================================
        # LATEST STATUS PER INSTRUMENT (BLOCK FAIL / STO)
        # =====================================================
        latest_records = CalibrationRecord.objects.order_by(
            "instrument", "-date"
        ).distinct("instrument")

        blocked_instruments = set(
            latest_records.filter(status__in=["FAIL", "STO"]).values_list(
                "instrument_id", flat=True
            )
        )

        # =====================================================
        # KPI COUNTS
        # =====================================================
        due_soon = overdue = scheduled = pending = 0

        for inst in instruments.exclude(id__in=blocked_instruments):
            next_due = inst.next_calibration_date()

            if not next_due:
                pending += 1
                continue

            if next_due < today:
                overdue += 1
                continue

            if today <= next_due <= today + timedelta(days=10):
                due_soon += 1
                continue

            # ✅ Scheduled KPI = next calibration date exists in selected year
            if next_due.year == year:
                scheduled += 1

        # =====================================================
        # COMPLETED (PASS + REWORK)
        # =====================================================
        completed = (
            CalibrationRecord.objects.filter(
                status__in=["PASS", "SERVICE"], date__year=year
            )
            .values("instrument")
            .distinct()
            .count()
        )
        # =====================================================
        # APPROVED COUNT (QA APPROVED)
        # =====================================================
        approved = (
            CalibrationRecord.objects.filter(is_approved=True, date__year=year)
            .values("instrument")
            .distinct()
            .count()
        )

        # =====================================================
        # DONUT (CURRENT MONTH RESULT)
        # =====================================================
        donut_qs = (
            CalibrationRecord.objects.filter(date__year=year, date__month=month)
            .values("status")
            .annotate(total=Count("id"))
        )

        donut = {d["status"]: d["total"] for d in donut_qs}

        # =====================================================
        # BAR 1 — MONTH-WISE SCHEDULED (NEXT CALIBRATION DATE)
        # =====================================================
        scheduled_counter = Counter()

        for inst in instruments.exclude(id__in=blocked_instruments):
            next_due = inst.next_calibration_date()

            if not next_due:
                continue

            if next_due.year != year:
                continue

            # ✅ GROUP BY NEXT CALIBRATION MONTH (NO TODAY CHECK)
            scheduled_counter[next_due.month] += 1

        scheduled_series = [scheduled_counter.get(i, 0) for i in range(1, 13)]

        # =====================================================
        # BAR 2 — MONTH-WISE COMPLETED (PASS + REWORK)
        # =====================================================
        completed_qs = (
            CalibrationRecord.objects.filter(
                status__in=["PASS", "SERVICE"], date__year=year
            )
            .annotate(m=TruncMonth("date"))
            .values("m")
            .annotate(total=Count("id"))
        )

        completed_map = {q["m"].month: q["total"] for q in completed_qs}

        completed_series = [completed_map.get(i, 0) for i in range(1, 13)]

        # =====================================================
        # MONTH LABELS (JAN → DEC)
        # =====================================================
        months = [f"{calendar.month_abbr[i]}{str(year)[-2:]}" for i in range(1, 13)]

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
            due_soon,
            overdue,
            scheduled,
            pending,
            completed,
            approved,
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
            "completed_series": completed_series,
            "current_status_labels": current_status_labels,
            "current_status_values": current_status_values,
            "year": year,
            "month": month,
        }

        return render(request, "instrumentcalib/calib_dashboard.html", context)
    else:
        AssetLogs.log(request, "2", "Unauthorized access to calibration_dashboard")
        logout(request)
        return redirect("signin")


@login_required(login_url="signin")
def sto_list(request):
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c"]:
        sto_records = CalibrationRecord.objects.filter(status="STO").order_by("-date")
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
def calibrated_parts(request):

    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c"]:

        # 🔹 Latest calibration record per instrument
        latest_record = CalibrationRecord.objects.filter(
            instrument=OuterRef("pk")
        ).order_by("-date")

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
def approve_calibration(request, record_id):
    """
    Approve a calibration that is in REWORK state.
    Updates the same CalibrationRecord.
    """

    record = get_object_or_404(CalibrationRecord, id=record_id)

    # Allow approval only for REWORK
    if record.status != "SERVICE":
        return redirect("calibrated_parts")

    record.status = "PASS"
    record.is_approved = True
    record.approved_by = request.user.username
    record.approved_at = timezone.now()

    record.save(
        update_fields=[
            "status",
            "is_approved",
            "approved_by",
            "approved_at",
        ]
    )

    return redirect("calibrated_parts")
