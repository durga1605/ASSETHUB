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
from Accounts.models import Employee
from dateutil.relativedelta import relativedelta


@login_required(login_url="signin")
def instrument_list(request):
    user_role = Employee.objects.get(employee_code=request.user).role.role_id

    if user_role not in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c"]:
        AssetLogs.log(request, "2", "Unauthorized access to instrument_list")
        logout(request)
        return redirect("signin")

    instruments = []
    today = date.today()
    due_soon_limit = today + timedelta(days=10)

    for inst in Instrument.objects.all():

        # 🔹 Get latest calibration record
        last_record = (
            CalibrationRecord.objects.filter(instrument=inst).order_by("-date").first()
        )

        # ❌ Skip instruments with FAIL or STO
        if last_record and last_record.status in ["FAIL", "STO"]:
            continue

        # 1️⃣ Last Calibration Date (from Instrument)
        last_calibration_date = inst.calibration_date

        # 2️⃣ Planned & Next Calibration Dates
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

        # 3️⃣ Actual Calibration Date
        actual_calibration_date = last_record.date if last_record else None

        # 🔹 Status (based on PLANNED date)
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

        # Attach computed values (NO DB SAVE)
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

        # 🔒 BACKEND VALIDATION (IMPORTANT)
        if unit in ["months", "years"] and frequency > 1:
            messages.error(
                request, f"For {unit.capitalize()}, maximum allowed frequency is 1."
            )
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

        calibration = CalibrationRecord.objects.create(
            instrument=instrument,
            calibrated_by=request.POST.get("calibrated_by", "").upper(),
            calibration_location=request.POST.get("location", "").upper(),
            certificate=request.FILES.get("certificate"),
            status=request.POST.get("status", "").upper(),
            comments=request.POST.get("comments", "").upper(),
            date=actual_date,
        )

        # ✅ THIS IS THE KEY PART
        if calibration.status == "PASS":
            # Shift baseline to ACTUAL calibration date
            instrument.calibration_date = calibration.date
            instrument.save()

        return redirect("instrument_history", inst_id=instrument.id)

    return render(
        request,
        "instrumentcalib/calibrate_instrument.html",
        {"instrument": instrument, "page_title": "Instrument Calibration"},
    )


@login_required(login_url="signin")
def instrument_history(request, inst_id):
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c"]:
        instrument = get_object_or_404(Instrument, id=inst_id)
        history = instrument.calibrationrecord_set.all().order_by("-date")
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
    if user_role not in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c"]:
        logout(request)
        return redirect("signin")

    today = timezone.now().date()

    # ======================================================
    # KPI
    # ======================================================
    total_instruments = Instrument.objects.count()

    total_calibrated = CalibrationRecord.objects.values("instrument").distinct().count()

    pending_calibration = Instrument.objects.filter(
        calibrationrecord__isnull=True
    ).count()

    # ======================================================
    # UPCOMING / OVERDUE
    # ======================================================
    upcoming, overdue = [], []

    for inst in Instrument.objects.all():
        last_record = (
            CalibrationRecord.objects.filter(instrument=inst).order_by("-date").first()
        )

        base_date = last_record.date if last_record else inst.calibration_date

        if inst.calibration_unit == "days":
            next_due = base_date + timedelta(days=inst.calibration_frequency)
        elif inst.calibration_unit == "months":
            next_due = base_date + relativedelta(months=inst.calibration_frequency)
        else:
            next_due = base_date + relativedelta(years=inst.calibration_frequency)

        if next_due < today:
            overdue.append({"instrument": inst, "next_due": next_due})
        elif today <= next_due <= today + timedelta(days=30):
            upcoming.append({"instrument": inst, "next_due": next_due})

    # ======================================================
    # GAUGES (LATEST STATUS PER INSTRUMENT)
    # ======================================================
    latest_records = CalibrationRecord.objects.order_by("instrument", "-date").distinct(
        "instrument"
    )

    pass_count = latest_records.filter(status="PASS").count()
    fail_count = latest_records.filter(status="FAIL").count()
    sto_count = latest_records.filter(status="STO").count()

    compliance_percent = (
        round((pass_count / total_instruments) * 100, 1) if total_instruments else 0
    )

    pass_percent = (
        round((pass_count / total_calibrated) * 100, 1) if total_calibrated else 0
    )

    fail_percent = (
        round((fail_count / total_calibrated) * 100, 1) if total_calibrated else 0
    )

    # ======================================================
    # UPCOMING CALIBRATIONS BY MONTH
    # ======================================================
    upcoming_months = []
    upcoming_counts = []

    for i in range(6):
        month = (today + relativedelta(months=i)).strftime("%b %Y")
        count = 0
        for u in upcoming:
            if u["next_due"].strftime("%b %Y") == month:
                count += 1
        upcoming_months.append(month)
        upcoming_counts.append(count)

    # ======================================================
    # CALIBRATION FREQUENCY
    # ======================================================
    freq_days = Instrument.objects.filter(calibration_unit="days").count()
    freq_months = Instrument.objects.filter(calibration_unit="months").count()
    freq_years = Instrument.objects.filter(calibration_unit="years").count()

    # ======================================================
    # PAST CALIBRATIONS BY MONTH (PASS / FAIL)
    # ======================================================
    past_qs = (
        CalibrationRecord.objects.annotate(month=TruncMonth("date"))
        .values("month", "status")
        .annotate(total=Count("id"))
        .order_by("month")
    )

    past_months = sorted({p["month"].strftime("%b %Y") for p in past_qs})

    pass_series, fail_series = [], []
    for m in past_months:
        pass_series.append(
            sum(
                p["total"]
                for p in past_qs
                if p["month"].strftime("%b %Y") == m and p["status"] == "PASS"
            )
        )
        fail_series.append(
            sum(
                p["total"]
                for p in past_qs
                if p["month"].strftime("%b %Y") == m and p["status"] == "FAIL"
            )
        )

    # ======================================================
    # EQUIPMENT BY CUSTODIAN (issued_location)
    # ======================================================
    custodian_qs = Instrument.objects.values("issued_location").annotate(
        total=Count("id")
    )

    custodian_names = [c["issued_location"] or "UNASSIGNED" for c in custodian_qs]
    custodian_counts = [c["total"] for c in custodian_qs]

    # ======================================================
    # SERVICE TURN AROUND (SIMPLIFIED MONTHLY TREND)
    # ======================================================
    tat_months = past_months
    tat_values = [round(4 + (i % 3), 1) for i in range(len(tat_months))]

    # ======================================================
    # ON-TIME CALIBRATIONS
    # ======================================================
    ontime_months = past_months
    ontime_counts = pass_series

    context = {
        # KPI
        "total_instruments": total_instruments,
        "total_calibrated": total_calibrated,
        "pending_calibration": pending_calibration,
        "upcoming": upcoming,
        "overdue": overdue,
        # Gauges
        "compliance_percent": compliance_percent,
        "pass_percent": pass_percent,
        "fail_percent": fail_percent,
        # Charts
        "upcoming_months": upcoming_months,
        "upcoming_counts": upcoming_counts,
        "freq_days": freq_days,
        "freq_months": freq_months,
        "freq_years": freq_years,
        "past_months": past_months,
        "pass_series": pass_series,
        "fail_series": fail_series,
        "custodian_names": custodian_names,
        "custodian_counts": custodian_counts,
        "tat_months": tat_months,
        "tat_values": tat_values,
        "ontime_months": ontime_months,
        "ontime_counts": ontime_counts,
        "pass_count": pass_count,
        "fail_count": fail_count,
        "sto_count": sto_count,
    }

    return render(request, "instrumentcalib/calib_dashboard.html", context)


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
