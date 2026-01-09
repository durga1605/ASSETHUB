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


@login_required(login_url="signin")
def instrument_list(request):
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c"]:
        instruments = []

        for inst in Instrument.objects.all():
            last_record = (
                CalibrationRecord.objects.filter(instrument=inst)
                .order_by("-date")
                .first()
            )

            # ❌ Skip instruments whose latest calibration FAILED
            if last_record and last_record.status == "FAIL":
                continue

            instruments.append(inst)

        today = date.today()
        due_soon_limit = today + timedelta(days=10)

        for inst in instruments:
            next_date = inst.next_calibration_date()  # CALL METHOD

            if not next_date:
                inst.status = "No Record"
            elif next_date < today:
                inst.status = "Overdue"
            elif today <= next_date <= due_soon_limit:
                inst.status = "Due Soon"
            else:
                inst.status = "Scheduled"

        return render(
            request,
            "instrumentcalib/instrument_list.html",
            {"instruments": instruments, "page_title": "Instrument Calibration"},
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


@login_required(login_url="signin")
def add_instrument(request):
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c"]:
        if request.method == "POST":

            inst_id = request.POST.get("instrument_id")
            calibration_date = request.POST.get("calibration_date")
            purchase_date = request.POST.get("purchase_date")

            calibration_date = datetime.strptime(calibration_date, "%Y-%m-%d").date()
            purchase_date = datetime.strptime(purchase_date, "%Y-%m-%d").date()

            if Instrument.objects.filter(instrument_id=inst_id).exists():
                messages.error(request, "Instrument ID already exists!")
                return redirect("add_instrument")

            Instrument.objects.create(
                instrument_id=inst_id,
                name=request.POST.get("name"),
                part_number=request.POST.get("part_number"),
                calibration_date=calibration_date,
                purchase_date=purchase_date,
                issued_location=request.POST.get("issued_location"),
                calibration_frequency=request.POST.get("frequency"),
                calibration_unit=request.POST.get("calibration_unit"),
            )

            messages.success(request, "Instrument added successfully!")
            return redirect("instrument_list")

        return render(
            request,
            "instrumentcalib/add_instrument.html",
            {"page_title": "Instrument Calibration"},
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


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

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c"]:
        instrument = get_object_or_404(Instrument, id=inst_id)

        if request.method == "POST":

            calibration = CalibrationRecord.objects.create(
                instrument=instrument,
                calibrated_by=request.POST.get("calibrated_by"),
                calibration_location=request.POST.get("location"),
                certificate=request.FILES.get("certificate"),
                status=request.POST.get("status"),
                comments=request.POST.get("comments"),
                date=request.POST.get("date"),
            )

            for detail in request.POST.getlist("master_details[]"):
                CalibrationMasterDetail.objects.create(
                    calibration=calibration, detail=detail
                )

            for f in request.FILES.getlist("master_files[]"):
                CalibrationMasterFile.objects.create(calibration=calibration, file=f)

            return redirect("instrument_history", inst_id=instrument.id)

        return render(
            request,
            "instrumentcalib/calibrate_instrument.html",
            {"instrument": instrument, "page_title": "Instrument Calibration"},
        )

    else:
        AssetLogs.log(request, "2", "Unauthorized access to calibrate_instrument")
        logout(request)
        return redirect("signin")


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
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c"]:
        today = timezone.now().date()
        first_day = today.replace(day=1)
        last_day = today.replace(day=calendar.monthrange(today.year, today.month)[1])

        # This Month Calibrations
        month_records = CalibrationRecord.objects.filter(
            date__range=[first_day, last_day]
        )

        instruments = Instrument.objects.all()
        combined = []

        for inst in instruments:
            last_record = (
                CalibrationRecord.objects.filter(instrument=inst)
                .order_by("-date")
                .first()
            )

            if last_record and last_record.next_calibration_date:
                next_due = last_record.next_calibration_date
            else:
                next_due = inst.calibration_date + timedelta(
                    days=inst.calibration_frequency
                )

            if next_due < today:
                status = "overdue"
            elif today <= next_due <= today + timedelta(days=30):
                status = "upcoming"
            else:
                status = "future"

            if status in ["overdue", "upcoming"]:
                combined.append(
                    {"instrument": inst, "next_due": next_due, "status": status}
                )

        upcoming = [i for i in combined if i["status"] == "upcoming"]
        overdue = [i for i in combined if i["status"] == "overdue"]

        # ------------------------------
        # NEW DASHBOARD CARD CALCULATIONS
        # ------------------------------

        # 1️⃣ Total instruments
        total_instruments = Instrument.objects.count()

        # 2️⃣ Total instruments that have at least 1 calibration record
        total_calibrated = (
            CalibrationRecord.objects.values("instrument").distinct().count()
        )

        # 3️⃣ Instruments with NO calibration record at all
        pending_calibration = Instrument.objects.filter(
            calibrationrecord__isnull=True
        ).count()

        # ------------------------------

        # Graph: Calibration count per month (past 6 months)
        last_6_months = today - timedelta(days=180)
        monthly_data = (
            CalibrationRecord.objects.filter(date__gte=last_6_months)
            .annotate(month=TruncMonth("date"))
            .values("month")
            .annotate(total=Count("id"))
            .order_by("month")
        )

        # Status distribution
        status_data = CalibrationRecord.objects.values("status").annotate(
            total=Count("status")
        )

        context = {
            "page_title": "Instrument Calibration Dashboard",
            "month_records": month_records,
            "upcoming": upcoming,
            "overdue": overdue,
            "monthly_data": list(monthly_data),
            "status_data": list(status_data),
            # NEW CARD CONTEXT
            "total_instruments": total_instruments,
            "total_calibrated": total_calibrated,
            "pending_calibration": pending_calibration,
        }

        return render(request, "instrumentcalib/calib_dashboard.html", context)
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")
