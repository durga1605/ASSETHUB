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
from django.db.models import OuterRef, Subquery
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
            if Instrument.objects.filter(
                instrument_id=inst_id, **instrument_filter
            ).exists():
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
            except Exception:
                pass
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
            except Exception:
                pass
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
                messages.error(
                    request,
                    f"{instrument.instrument_id} is already calibrated on {actual_date}.",
                )
                return redirect("calibrate_instrument", inst_id=instrument.id)
            # ✅ FILE SIZE VALIDATION
            if certificate and certificate.size > 7 * 1024 * 1024:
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
            except Exception:
                pass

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
def check_instrument_id(request):
    employee = Employee.objects.get(employee_code=request.user)
    instrument_id = request.GET.get("instrument_id", "").strip()
    exists = Instrument.objects.filter(
        instrument_id=instrument_id, plant=employee.plant
    ).exists()
    return JsonResponse({"exists": exists})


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
            status, planned = get_instrument_status(inst, today)

            if not planned:
                continue

            if planned.year != year:
                continue

            scheduled_counter[planned.month] += 1

        scheduled_series = [scheduled_counter.get(i, 0) for i in range(1, 13)]
        scheduled_12_counter = Counter()

        for inst in Instrument.objects.filter(**instrument_filter):
            status, planned = get_instrument_status(inst, today)

            if not planned:
                continue

            if start_date <= planned.replace(day=1) <= end_date:
                key = (planned.year, planned.month)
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
        except Exception:
            pass

        # 🔥 Redirect back to same instrument history page
        return redirect(
            "instrument_calibration_history", instrument_id=record.instrument.id
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to calibrated_parts")
        logout(request)
        return redirect("signin")


@login_required(login_url="signin")
def add_location(request):

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:

        if user_role in ["2", "4b"]:
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
            plant_code = selected_plant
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

        if request.method == "POST":

            location_names = request.POST.getlist("location_name[]")

            if not location_names:
                messages.error(request, "At least one location name is required.")
                return redirect("add_location")

            plant = Plant.objects.get(code=plant_code)

            division = None
            if plant_code == "123":
                division = Division.objects.get(code=selected_division)

            for name in location_names:

                name = name.strip().upper()

                if not name:
                    continue

                if LocationMaster.objects.filter(
                    location_name=name, **instrument_filter
                ).exists():
                    messages.error(request, f"Location '{name}' already exists.")
                    return redirect("add_location")

                LocationMaster.objects.create(
                    location_name=name,
                    plant=plant,
                    division=division,
                )

            messages.success(request, "Location(s) added successfully.")
            return redirect("add_location")

        locations = LocationMaster.objects.filter(**instrument_filter).order_by(
            "location_name"
        )

        return render(
            request,
            "instrumentcalib/add_location.html",
            {
                "page_title": "Location Master",
                "locations": locations,
            },
        )

    else:
        AssetLogs.log(request, "2", "Unauthorized access to add_location")
        return redirect("signin")


@login_required(login_url="signin")
def edit_location(request, pk):
    if request.method == "POST":
        employee = Employee.objects.get(employee=request.user)
        loc = get_object_or_404(LocationMaster, pk=pk)
        name = request.POST.get("location_name", "").strip().upper()

        if not name:
            return JsonResponse({"error": "Invalid name"}, status=400)

        if (
            LocationMaster.objects.exclude(pk=pk)
            .filter(location_name=name, plant=employee.plant)
            .exists()
        ):
            return JsonResponse({"error": "Already exists"}, status=400)

        loc.location_name = name
        loc.save()
        return JsonResponse({"success": True})


@login_required(login_url="signin")
def delete_location(request, pk):
    if request.method == "POST":
        loc = get_object_or_404(LocationMaster, pk=pk)
        loc.delete()
        return JsonResponse({"success": True})


@login_required(login_url="signin")
def check_gauge_duplicate(request):
    employee = Employee.objects.get(employee_code=request.user)
    plant = employee.plant

    names = request.POST.getlist("gauge_name[]")

    for name in names:
        name = name.strip().upper()

        if GaugeMaster.objects.filter(gauge_name=name, plant=plant).exists():
            return JsonResponse({"duplicate": True, "name": name})

    return JsonResponse({"duplicate": False})


@login_required(login_url="signin")
def add_gauge(request):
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

        if request.method == "POST":
            gauge_names = request.POST.getlist("gauge_name[]")
            procedure_file = request.FILES.get("procedure_file")

            if not gauge_names:
                messages.error(request, "At least one gauge name is required.")
                return redirect("add_gauge")

            if procedure_file and procedure_file.size > 7 * 1024 * 1024:
                messages.error(request, "Procedure file must not exceed 7 MB.")
                return redirect("add_gauge")
            plant = Plant.objects.get(code=plant_code)

            division = None
            if plant_code == "123":
                if not selected_division:
                    messages.error(request, "Please select a division.")
                    return redirect("select_plant")
                division = Division.objects.get(code=selected_division)

            for name in gauge_names:
                name = name.strip().upper()

                if not name:
                    continue

                if GaugeMaster.objects.filter(
                    gauge_name=name, **instrument_filter
                ).exists():
                    messages.error(request, f"Gauge '{name}' already exists.")
                    return redirect("add_gauge")

                GaugeMaster.objects.create(
                    plant=plant,
                    division=division,
                    gauge_name=name,
                    procedure_file=procedure_file,
                    location=None,
                )

            messages.success(request, "Gauge(s) added successfully.")
            return redirect("add_gauge")

        # ✅ LIST FOR DATATABLE
        gauges = GaugeMaster.objects.filter(**instrument_filter).order_by("gauge_name")

        return render(
            request,
            "instrumentcalib/add_guage.html",
            {
                "page_title": "Gauge Master",
                "gauges": gauges,
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to add_gauge")
        return redirect("signin")


@login_required(login_url="signin")
def edit_gauge(request, pk):
    if request.method == "POST":
        employee = Employee.objects.get(employee_code=request.user)
        gauge = get_object_or_404(GaugeMaster, pk=pk)
        name = request.POST.get("gauge_name", "").strip().upper()

        if not name:
            return JsonResponse({"error": "Invalid gauge name"}, status=400)

        if (
            GaugeMaster.objects.exclude(pk=pk)
            .filter(gauge_name=name, plant=employee.plant)
            .exists()
        ):
            return JsonResponse({"error": "Gauge already exists"}, status=400)

        gauge.gauge_name = name
        gauge.save()

        return JsonResponse({"success": True})


@login_required(login_url="signin")
def delete_gauge(request, pk):
    if request.method == "POST":
        gauge = get_object_or_404(GaugeMaster, pk=pk)
        gauge.delete()
        return JsonResponse({"success": True})


@login_required(login_url="signin")
def add_username(request):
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
        if request.method == "POST":
            usernames = request.POST.getlist("username[]")

            if not usernames:
                messages.error(request, "At least one username is required.")
                return redirect("add_username")
            plant = Plant.objects.get(code=plant_code)

            division = None
            if plant_code == "123":
                division = Division.objects.get(code=selected_division)
            for name in usernames:
                name = name.strip()

                if not name:
                    continue

                if UserNameMaster.objects.filter(
                    username__iexact=name, **instrument_filter
                ).exists():
                    messages.error(request, f"Username '{name}' already exists.")
                    return redirect("add_username")

                UserNameMaster.objects.create(
                    username=name, plant=plant, division=division
                )

            messages.success(request, "Username(s) added successfully.")
            return redirect("add_username")

        # ✅ LIST FOR TABLE
        usernames = UserNameMaster.objects.filter(**instrument_filter).order_by(
            "username"
        )

        return render(
            request,
            "instrumentcalib/add_username.html",
            {
                "page_title": "Username Master",
                "usernames": usernames,
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to add_username")
        return redirect("signin")


@login_required(login_url="signin")
def edit_username(request, pk):
    employee = Employee.objects.get(employee_code=request.user)

    if request.method == "POST":
        user = get_object_or_404(UserNameMaster, pk=pk)
        name = request.POST.get("username", "").strip()

        if not name:
            return JsonResponse({"error": "Invalid username"}, status=400)

        if (
            UserNameMaster.objects.exclude(pk=pk)
            .filter(username__iexact=name, plant=employee.plant)
            .exists()
        ):
            return JsonResponse({"error": "Username already exists"}, status=400)

        user.username = name
        user.save()

        return JsonResponse({"success": True})


@login_required(login_url="signin")
def delete_username(request, pk):
    if request.method == "POST":
        user = get_object_or_404(UserNameMaster, pk=pk)
        user.delete()
        return JsonResponse({"success": True})


def instrument_master(request):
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
        if request.method == "POST":
            instrument_id = request.POST.get("instrument_id")
            due_date = request.POST.get("due_date")
            certificate = request.FILES.get("certificate")
            plant = Plant.objects.get(code=plant_code)

            division = None
            if plant_code == "123":
                division = Division.objects.get(code=selected_division)
            InstrumentMaster.objects.create(
                plant=plant,
                division=division,
                instrument_id=instrument_id.upper(),
                due_date=due_date,
                certificate=certificate,
            )

            return redirect("instrument_master")

        masters = InstrumentMaster.objects.filter(**instrument_filter).order_by("-id")

        return render(request, "instrumentcalib/add_master.html", {"masters": masters})
    else:
        AssetLogs.log(request, "2", "Unauthorized access to add_username")
        return redirect("signin")


def edit_instrument_master(request, pk):

    master = get_object_or_404(InstrumentMaster, pk=pk)

    if request.method == "POST":
        instrument_id = request.POST.get("instrument_id")

        master.instrument_id = instrument_id.upper()
        master.save()

        return JsonResponse({"status": "success"})

    return JsonResponse({"error": "Invalid request"}, status=400)


def delete_instrument_master(request, pk):

    master = get_object_or_404(InstrumentMaster, pk=pk)
    master_id = master.instrument_id
    master.delete()

    # Log instrument master deletion
    try:
        CreateLog(request, "INFO", f"Instrument master deleted: {master_id}")
    except Exception:
        pass

    return JsonResponse({"status": "deleted"})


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
            "instrumentcalib/instrument_calibration_history.html",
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
                messages.error(request, "Please select an instrument")
                return redirect("instrument_request")

            try:
                instrument = Instrument.objects.get(id=instrument_id)
            except Instrument.DoesNotExist:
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

            req = InstrumentRequest.objects.get(id=request_id)
            instrument = Instrument.objects.get(id=instrument_id)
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
            instrument.save()
            req.status = "ISSUED"
            req.save()

            # Log instrument issue
            CreateLog(
                request,
                "INFO",
                f"Instrument issued: {instrument.instrument_id} - Issued by: {request.user}",
            )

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

        # 🔹 Get all instruments with same name
        instruments = Instrument.objects.filter(
            **instrument_filter, name=req.instrument.name
        )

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

    issue = InstrumentIssue.objects.filter(request_id=request_id).first()

    if not issue:
        messages.error(request, "No issue record found!")
        return redirect("issue_instrument")

    if issue.return_date:
        messages.warning(request, "Already received")
        return redirect("issue_instrument")

    instrument = issue.instrument

    # mark return completion
    issue.return_date = timezone.now()
    issue.returned_by = request.user.first_name
    issue.save()

    # unlock instrument
    instrument.is_issued = False
    instrument.current_location = "STORE"
    instrument.save()

    messages.success(request, "Instrument received back to store!")
    return redirect("issue_instrument")


@login_required(login_url="signin")
def instrument_history(request, instrument_id):

    history = (
        InstrumentIssue.objects.filter(instrument_id=instrument_id)
        .select_related("request")
        .order_by("-issue_date")
    )

    return render(
        request,
        "instrumentcalib/tracking_history.html",
        {"history": history},
    )


@login_required(login_url="signin")
def return_instrument(request, request_id):

    req = InstrumentRequest.objects.get(id=request_id)

    if req.status != "ISSUED":
        messages.error(request, "Invalid return action")
        return redirect("instrument_request")

    req.status = "RETURNED"
    req.save()

    messages.success(request, "Instrument returned by user. Waiting for store receive.")
    return redirect("instrument_request")
