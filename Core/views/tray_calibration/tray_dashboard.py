"""Tray Calibration Dashboard view + API endpoint."""

import calendar
import json
from collections import Counter
from datetime import timedelta

from dateutil.relativedelta import relativedelta
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.db.models.functions import TruncMonth
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone

from Accounts.models import Employee
from Core.models.extra import AssetLogs
from Core.models.tray_calibration import (
    TrayCalibration,
    TrayCleaningRecord,
)

from .utils import (
    ALLOWED_ROLES,
    apply_division_filter,
    get_plant_division_filter,
    log_error,
)


# ─── Helpers ──────────────────────────────────────────────────────────────────


def _tray_status(tray, today):
    """Return 'OVERDUE' | 'DUE SOON' | 'SCHEDULED' | 'NO PLAN'."""
    due_soon_limit = today + timedelta(days=10)
    nd = tray.next_cleaning_date
    if not nd:
        return "NO PLAN"
    if nd < today:
        return "OVERDUE"
    if today <= nd <= due_soon_limit:
        return "DUE SOON"
    return "SCHEDULED"


def _get_tray_filter(request):
    """Return (employee, tray_filter, plant_code, selected_division) or redirect sentinel."""
    employee, plant_filter, plant_code, selected_division = get_plant_division_filter(
        request
    )
    if plant_code is None:
        return None, None, None, None
    tray_filter = apply_division_filter(plant_filter, plant_code, selected_division)
    return employee, tray_filter, plant_code, selected_division


# ─── KPI counts ───────────────────────────────────────────────────────────────


def _get_kpi_counts(tray_filter, today):
    trays = TrayCalibration.objects.filter(**tray_filter)
    total = trays.count()
    overdue = due_soon = scheduled = no_plan = 0
    for t in trays:
        st = _tray_status(t, today)
        if st == "OVERDUE":
            overdue += 1
        elif st == "DUE SOON":
            due_soon += 1
        elif st == "SCHEDULED":
            scheduled += 1
        else:
            no_plan += 1

    record_filter = {f"tray__{k}": v for k, v in tray_filter.items()}
    completed = TrayCleaningRecord.objects.filter(**record_filter).count()
    approved = TrayCleaningRecord.objects.filter(
        **record_filter, is_approved=True
    ).count()

    return {
        "total_trays": total,
        "overdue": overdue,
        "due_soon": due_soon,
        "scheduled": scheduled,
        "no_plan": no_plan,
        "completed": completed,
        "approved": approved,
    }


# ─── Chart data ───────────────────────────────────────────────────────────────


def _get_chart_data(tray_filter, today, year, month):
    record_filter = {f"tray__{k}": v for k, v in tray_filter.items()}

    # ── Current-month result donut (status-wise) ──────────────────────────
    cm_records = TrayCleaningRecord.objects.filter(
        **record_filter,
        calibration_date__year=year,
        calibration_date__month=month,
    ).select_related("status")

    status_counter = Counter()
    for r in cm_records:
        label = r.status.status_name if r.status else "UNKNOWN"
        status_counter[label] += 1

    donut_data = [{"name": k, "y": v} for k, v in status_counter.items()]
    cm_total = sum(status_counter.values())

    # ── Type-wise tray counts (pie) ───────────────────────────────────────
    type_qs = (
        TrayCalibration.objects.filter(**tray_filter)
        .exclude(tray_type__isnull=True)
        .values("tray_type__tray_type")
        .annotate(total=Count("id"))
        .order_by("tray_type__tray_type")
    )
    type_donut = [{"name": t["tray_type__tray_type"], "y": t["total"]} for t in type_qs]

    # ── Location-wise tray counts (pie) ───────────────────────────────────
    loc_qs = (
        TrayCalibration.objects.filter(**tray_filter)
        .exclude(tray_issued_location__isnull=True)
        .values("tray_issued_location__location_name")
        .annotate(total=Count("id"))
        .order_by("tray_issued_location__location_name")
    )
    loc_donut = [
        {"name": l["tray_issued_location__location_name"], "y": l["total"]}
        for l in loc_qs
    ]

    # ── 2026 / year schedule (bar) ─────────────────────────────────────────
    months_labels = [f"{calendar.month_abbr[i]}{str(year)[-2:]}" for i in range(1, 13)]
    sched_counter = Counter()
    for t in TrayCalibration.objects.filter(**tray_filter):
        nd = t.next_cleaning_date
        if nd and nd.year == year:
            sched_counter[nd.month] += 1
    scheduled_series = [sched_counter.get(i, 0) for i in range(1, 13)]

    # ── Current-month status bar ───────────────────────────────────────────
    cm_overdue = cm_due_soon = cm_scheduled = cm_no_plan = 0
    for t in TrayCalibration.objects.filter(**tray_filter):
        nd = t.next_cleaning_date
        if not nd or nd.year != year or nd.month != month:
            continue
        st = _tray_status(t, today)
        if st == "OVERDUE":
            cm_overdue += 1
        elif st == "DUE SOON":
            cm_due_soon += 1
        elif st == "SCHEDULED":
            cm_scheduled += 1
        else:
            cm_no_plan += 1

    cm_completed = TrayCleaningRecord.objects.filter(
        **record_filter,
        calibration_date__year=year,
        calibration_date__month=month,
    ).count()
    cm_approved = TrayCleaningRecord.objects.filter(
        **record_filter,
        calibration_date__year=year,
        calibration_date__month=month,
        is_approved=True,
    ).count()

    # ── Scheduled vs Completed last 12 months ─────────────────────────────
    end_date = today.replace(day=1)
    start_date = end_date - relativedelta(months=11)
    month_list = []
    cur = start_date
    while cur <= end_date:
        month_list.append(cur)
        cur += relativedelta(months=1)
    months_12_labels = [
        f"{calendar.month_abbr[m.month]}{str(m.year)[-2:]}" for m in month_list
    ]

    sched_12 = Counter()
    for t in TrayCalibration.objects.filter(**tray_filter):
        nd = t.next_cleaning_date
        if nd:
            key = nd.replace(day=1)
            if start_date <= key <= end_date:
                sched_12[(nd.year, nd.month)] += 1

    comp_qs = (
        TrayCleaningRecord.objects.filter(
            **record_filter,
            calibration_date__gte=start_date,
            calibration_date__lte=end_date + relativedelta(months=1),
        )
        .annotate(m=TruncMonth("calibration_date"))
        .values("m")
        .annotate(total=Count("id"))
    )
    comp_map = {(q["m"].year, q["m"].month): q["total"] for q in comp_qs}

    scheduled_12_series = [sched_12.get((m.year, m.month), 0) for m in month_list]
    completed_12_series = [comp_map.get((m.year, m.month), 0) for m in month_list]

    return {
        "donut_data": donut_data,
        "cm_total": cm_total,
        "type_donut": type_donut,
        "loc_donut": loc_donut,
        "months_labels": months_labels,
        "scheduled_series": scheduled_series,
        "months_12_labels": months_12_labels,
        "scheduled_12_series": scheduled_12_series,
        "completed_12_series": completed_12_series,
        "cm_due_soon": cm_due_soon,
        "cm_overdue": cm_overdue,
        "cm_scheduled": cm_scheduled,
        "cm_no_plan": cm_no_plan,
        "cm_completed": cm_completed,
        "cm_approved": cm_approved,
        "year": year,
    }


# ─── Views ────────────────────────────────────────────────────────────────────


@login_required(login_url="signin")
def tray_dashboard(request):
    """Render the Tray Calibration Dashboard."""
    employee = Employee.objects.get(employee_code=request.user)
    if employee.role.role_id not in ALLOWED_ROLES:
        AssetLogs.log(request, "2", "Unauthorized access to tray_dashboard")
        log_error(request, "Unauthorized access to tray_dashboard")
        logout(request)
        return redirect("signin")

    _, tray_filter, plant_code, _ = _get_tray_filter(request)
    if tray_filter is None:
        return redirect("select_plant")

    today = timezone.now().date()
    kpi = _get_kpi_counts(tray_filter, today)

    context = {
        **kpi,
        "page_title": "Tray Calibration Dashboard",
        "tray_dashboard_api_url": reverse("tray_dashboard_data"),
        "tray_dashboard_json": json.dumps(
            {"tray_list_url": reverse("tray_calibration_list")}
        ),
    }
    return render(request, "tray_calibration/tray_dashboard.html", context)


@login_required(login_url="signin")
def tray_dashboard_data(request):
    """API — chart data for the Tray Calibration Dashboard."""
    employee = Employee.objects.get(employee_code=request.user)
    if employee.role.role_id not in ALLOWED_ROLES:
        return JsonResponse({"error": "Unauthorized"}, status=403)

    _, tray_filter, plant_code, _ = _get_tray_filter(request)
    if tray_filter is None:
        return JsonResponse({"error": "Select plant first"}, status=400)

    today = timezone.now().date()
    year = int(request.GET.get("year", today.year))
    month = int(request.GET.get("month", today.month))

    data = _get_chart_data(tray_filter, today, year, month)
    data["tray_list_url"] = reverse("tray_calibration_list")
    return JsonResponse(data)
