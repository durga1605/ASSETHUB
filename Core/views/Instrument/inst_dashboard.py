"""Django views for instrument calibration management"""

import calendar
import json
from collections import Counter
from datetime import timedelta
from dateutil.relativedelta import relativedelta
from django.shortcuts import render, redirect
from django.utils import timezone
from django.http import JsonResponse
from django.db.models import Count, OuterRef, Subquery
from django.contrib.auth.decorators import login_required
from django.db.models.functions import TruncMonth
from django.contrib.auth import logout
from django.urls import reverse
from django.db.models import Q
from Accounts.models import Employee

from ...models.extra import AssetLogs
from ...models.instruments import (
    Instrument,
    CalibrationRecord,
    InstrumentIssue,
    CalibrationMonthCount,
)

READ_ONLY_ROLES = ["1"]


def get_dashboard_access(request):
    """Determine dashboard access and filters based on user role and session."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    if user_role not in [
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
    ]:
        return None

    selected_plant = request.session.get("selected_plant")
    if user_role in ["2", "4b"]:
        if not selected_plant:
            return "select_plant"
        plant_filter = {"plant__code": selected_plant}
        plant_code = selected_plant
    else:
        plant_filter = {"plant": employee.plant}
        plant_code = employee.plant.code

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

    return {"employee": employee, "instrument_filter": instrument_filter}


def get_instruments_with_latest_record(instrument_filter):
    """Get instruments annotated with their latest calibration record date and status."""
    latest_record = CalibrationRecord.objects.filter(
        instrument=OuterRef("pk")
    ).order_by("-date")
    return Instrument.objects.filter(**instrument_filter).annotate(
        latest_record_date=Subquery(latest_record.values("date")[:1]),
        latest_record_status=Subquery(latest_record.values("status")[:1]),
    )


def get_dashboard_status(inst, today):
    """Determine the dashboard status of an instrument."""
    due_soon_limit = today + timedelta(days=10)
    if getattr(inst, "latest_record_status", None) in ["FAIL", "STO"]:
        return "BLOCKED", None

    last_calibration_date = inst.calibration_date
    if inst.calibration_unit == "days":
        planned = last_calibration_date + timedelta(days=inst.calibration_frequency)
    elif inst.calibration_unit == "months":
        planned = last_calibration_date + relativedelta(
            months=inst.calibration_frequency
        )
    elif inst.calibration_unit == "years":
        planned = last_calibration_date + relativedelta(
            years=inst.calibration_frequency
        )
    else:
        return "NO PLAN", None

    if planned < today:
        return "OVERDUE", planned
    if today <= planned <= due_soon_limit:
        return "DUE SOON", planned
    return "SCHEDULED", planned


def plan_filter_from_instrument_filter(instrument_filter):
    """Convert instrument filter to a filter suitable for CalibrationMonthCount."""
    return {
        key: value
        for key, value in instrument_filter.items()
        if key in {"plant", "plant__code", "division", "division__code"}
    }


def get_dashboard_counts(instrument_filter, today):
    """Calculate counts for dashboard summary based on instrument status."""
    instruments = get_instruments_with_latest_record(instrument_filter)
    due_soon = overdue = scheduled = pending = 0
    for inst in instruments:
        status, _ = get_dashboard_status(inst, today)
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

    total_instruments = instruments.values("instrument_id").distinct().count()
    latest_records = (
        CalibrationRecord.objects.filter(**instrument_filter)
        .order_by("instrument", "-date")
        .distinct("instrument")
    )
    fail_count = latest_records.filter(status="FAIL").count()
    sto_count = latest_records.filter(status="STO").count()
    service_count = latest_records.filter(status="SERVICE").count()
    completed = CalibrationRecord.objects.filter(
        status__in=["PASS"], **instrument_filter
    ).count()
    approved = CalibrationRecord.objects.filter(
        is_approved=True, **instrument_filter
    ).count()

    return {
        "total_instruments": total_instruments,
        "due_soon": due_soon,
        "overdue": overdue,
        "scheduled": scheduled,
        "pending": pending,
        "completed": completed,
        "approved": approved,
        "fail_count": fail_count,
        "sto_count": sto_count,
        "service_count": service_count,
    }


def get_dashboard_chart_data(instrument_filter, today, year, month):
    """To get chart data and visialize it"""
    donut_qs = (
        CalibrationRecord.objects.filter(
            date__year=year, date__month=month, **instrument_filter
        )
        .values("status")
        .annotate(total=Count("id"))
    )
    donut = {d["status"]: d["total"] for d in donut_qs}

    end_date = today.replace(day=1)
    start_date = end_date - relativedelta(months=11)
    month_list = []
    current = start_date
    while current <= end_date:
        month_list.append(current)
        current += relativedelta(months=1)

    months_12 = [
        f"{calendar.month_abbr[m.month]}{str(m.year)[-2:]}" for m in month_list
    ]
    months = [f"{calendar.month_abbr[i]}{str(year)[-2:]}" for i in range(1, 13)]

    scheduled_counter = Counter()
    scheduled_12_counter = Counter()
    cm_due_soon = cm_overdue = cm_scheduled = cm_pending = 0

    instruments = get_instruments_with_latest_record(instrument_filter)
    for inst in instruments:
        status, planned = get_dashboard_status(inst, today)
        if status != "BLOCKED" and planned:
            if planned.year == year and planned.month == month:
                if status == "OVERDUE":
                    cm_overdue += 1
                elif status == "DUE SOON":
                    cm_due_soon += 1
                elif status == "SCHEDULED":
                    cm_scheduled += 1
                else:
                    cm_pending += 1

        last_date = inst.latest_record_date or inst.calibration_date
        last_status = inst.latest_record_status
        if not last_date or last_status in ["FAIL", "STO"]:
            continue

        if inst.calibration_unit == "days":
            scheduled_date = last_date + timedelta(days=inst.calibration_frequency)
        elif inst.calibration_unit == "months":
            scheduled_date = last_date + relativedelta(
                months=inst.calibration_frequency
            )
        elif inst.calibration_unit == "years":
            scheduled_date = last_date + relativedelta(years=inst.calibration_frequency)
        else:
            continue

        if scheduled_date.year == year:
            scheduled_counter[scheduled_date.month] += 1
        if start_date <= scheduled_date.replace(day=1) <= end_date:
            key = (scheduled_date.year, scheduled_date.month)
            scheduled_12_counter[key] += 1

    scheduled_series = [scheduled_counter.get(i, 0) for i in range(1, 13)]
    scheduled_12_series = [
        scheduled_12_counter.get((m.year, m.month), 0) for m in month_list
    ]

    saved_filter = plan_filter_from_instrument_filter(instrument_filter)

    plan_year_qs = CalibrationMonthCount.objects.filter(
        month__year=year, **saved_filter
    )
    plan_map = {q.month.month: q.scheduled_count for q in plan_year_qs}
    scheduled_series = [plan_map.get(i, 0) for i in range(1, 13)]

    plan_12_qs = CalibrationMonthCount.objects.filter(
        month__range=(start_date, end_date), **saved_filter
    )
    plan_12_map = {(q.month.year, q.month.month): q.scheduled_count for q in plan_12_qs}
    scheduled_12_series = [plan_12_map.get((m.year, m.month), 0) for m in month_list]

    cm_scheduled_data = CalibrationMonthCount.objects.filter(
        month__year=year,
        month__month=month,
        **saved_filter,
    ).aggregate(total=Count("scheduled_count"))
    cm_scheduled = cm_scheduled_data["total"] or 0

    if not any(scheduled_series):
        scheduled_counter = Counter()
        scheduled_12_counter = Counter()
        for inst in instruments:
            status, planned = get_dashboard_status(inst, today)
            last_date = inst.latest_record_date or inst.calibration_date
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

            if scheduled_date.year == year:
                scheduled_counter[scheduled_date.month] += 1
            if start_date <= scheduled_date.replace(day=1) <= end_date:
                key = (scheduled_date.year, scheduled_date.month)
                scheduled_12_counter[key] += 1

        scheduled_series = [scheduled_counter.get(i, 0) for i in range(1, 13)]
        scheduled_12_series = [
            scheduled_12_counter.get((m.year, m.month), 0) for m in month_list
        ]
        cm_scheduled = sum(
            1
            for inst in instruments
            if get_dashboard_status(inst, today)[0] == "SCHEDULED"
            and get_dashboard_status(inst, today)[1]
            and get_dashboard_status(inst, today)[1].year == year
            and get_dashboard_status(inst, today)[1].month == month
        )

    completed_qs = (
        CalibrationRecord.objects.filter(
            status__in=["PASS"],
            date__gte=start_date,
            date__lte=end_date + relativedelta(months=1),
            **instrument_filter,
        )
        .annotate(m=TruncMonth("date"))
        .values("m")
        .annotate(total=Count("id"))
    )
    completed_map = {(q["m"].year, q["m"].month): q["total"] for q in completed_qs}
    completed_12_series = [completed_map.get((m.year, m.month), 0) for m in month_list]

    gauge_qs = (
        Instrument.objects.exclude(name__isnull=True)
        .filter(**instrument_filter)
        .exclude(name__exact="")
        .values("name")
        .annotate(total=Count("id"))
        .order_by("name")
    )
    gauge_donut = [{"name": g["name"], "y": g["total"]} for g in gauge_qs]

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
            "name": loc["issued_location"],
            "y": loc["total"],
            "part_no": loc["part_number"],
        }
        for loc in location_qs
    ]

    return {
        "donut": donut,
        "months": months,
        "scheduled_series": scheduled_series,
        "months_12": months_12,
        "scheduled_12_series": scheduled_12_series,
        "completed_12_series": completed_12_series,
        "gauge_donut": gauge_donut,
        "location_donut": location_donut,
        "current_status_labels": [
            "Due Soon",
            "Over Due",
            "Scheduled",
            "Pending",
            "Completed",
            "Approved",
        ],
        "cm_due_soon": cm_due_soon,
        "cm_overdue": cm_overdue,
        "cm_scheduled": cm_scheduled,
        "cm_pending": cm_pending,
        "cm_completed": CalibrationRecord.objects.filter(
            status__in=["PASS"],
            date__year=year,
            date__month=month,
            **instrument_filter,
        ).count(),
        "cm_approved": CalibrationRecord.objects.filter(
            is_approved=True,
            date__year=year,
            date__month=month,
            **instrument_filter,
        ).count(),
        "year": year,
    }


@login_required(login_url="signin")
def calibration_dashboard(request):
    """Render the calibration dashboard with summary counts and charts."""
    access = get_dashboard_access(request)
    if access is None:
        AssetLogs.log(request, "2", "Unauthorized access to calibration_dashboard")
        logout(request)
        return redirect("signin")

    if access == "select_plant":
        return redirect("select_plant")

    today = timezone.now().date()
    counts = get_dashboard_counts(access["instrument_filter"], today)
    context = {
        **counts,
        "page_title": "Calibration Dashboard",
        "instrument_list_url": reverse("instrument_list"),
        "calib_dashboard_api_url": reverse("calibration_dashboard_data"),
        "calib_dashboard_json": json.dumps(
            {"instrument_list_url": reverse("instrument_list")}
        ),
    }

    return render(request, "instrumentcalib/calib_dashboard.html", context)


@login_required(login_url="signin")
def calibration_dashboard_data(request):
    """API endpoint to provide data for calibration dashboard charts."""
    access = get_dashboard_access(request)
    if access is None:
        return JsonResponse({"error": "Unauthorized"}, status=403)
    if access == "select_plant":
        return JsonResponse({"error": "Select plant first"}, status=400)

    today = timezone.now().date()
    year = int(request.GET.get("year", today.year))
    month = int(request.GET.get("month", today.month))
    chart_data = get_dashboard_chart_data(
        access["instrument_filter"], today, year, month
    )
    chart_data["instrument_list_url"] = reverse("instrument_list")
    return JsonResponse(chart_data)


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

    AssetLogs.log(request, "2", "Unauthorized access to instrument_tracking")
    logout(request)
    return redirect("signin")
