"""Tray Calibration Dashboard view + API endpoint."""

import calendar
import json
from collections import Counter
from datetime import datetime, timedelta

from dateutil.relativedelta import relativedelta
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum
from django.db.models.functions import TruncMonth
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone

from Accounts.models import Employee
from Core.models.extra import AssetLogs
from Core.models.tray_calibration import (
    StockLocation,
    StoreWiseTraystock,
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


def _aggregate_iss_rec_monthly(stock_filter):
    """Sum issued/received qty grouped by month for pie chart."""
    qs = (
        StoreWiseTraystock.objects.filter(**stock_filter)
        .annotate(m=TruncMonth("date"))
        .values("m")
        .annotate(issued=Sum("issued_qty"), received=Sum("received_qty"))
        .order_by("m")
    )
    rows = []
    for q in qs:
        issued = q["issued"] or 0
        received = q["received"] or 0
        total = issued + received
        if total <= 0:
            continue
        rows.append(
            {
                "name": f"{calendar.month_abbr[q['m'].month]}{str(q['m'].year)[-2:]}",
                "issued": issued,
                "received": received,
                "y": total,
            }
        )
    return rows


def _aggregate_iss_rec_daily(stock_filter, day_label_fmt="%d"):
    """Sum issued/received qty grouped by day for pie chart."""
    qs = (
        StoreWiseTraystock.objects.filter(**stock_filter)
        .values("date")
        .annotate(issued=Sum("issued_qty"), received=Sum("received_qty"))
        .order_by("date")
    )
    rows = []
    for q in qs:
        issued = q["issued"] or 0
        received = q["received"] or 0
        total = issued + received
        if total <= 0:
            continue
        rows.append(
            {
                "name": q["date"].strftime(day_label_fmt),
                "issued": issued,
                "received": received,
                "y": total,
            }
        )
    return rows


def _iss_rec_totals_from_filter(stock_filter):
    """Grand totals for subtitle — independent of pie slice grouping."""
    agg = StoreWiseTraystock.objects.filter(**stock_filter).aggregate(
        issued=Sum("issued_qty"),
        received=Sum("received_qty"),
    )
    return {
        "issued": agg["issued"] or 0,
        "received": agg["received"] or 0,
    }


def _get_chart_data(
    tray_filter, today, year, month, start_date=None, end_date=None, location_id=None
):
    record_filter = {f"tray__{k}": v for k, v in tray_filter.items()}

    if start_date and end_date:
        cm_records = TrayCleaningRecord.objects.filter(
            **record_filter,
            calibration_date__gte=start_date,
            calibration_date__lte=end_date,
        ).select_related("status")
        chart_year = start_date.year
        chart_month = start_date.month
    else:
        cm_records = TrayCleaningRecord.objects.filter(
            **record_filter,
            calibration_date__year=year,
            calibration_date__month=month,
        ).select_related("status")
        chart_year = year
        chart_month = month

    status_counter = Counter()
    for r in cm_records:
        label = r.status.status_name if r.status else "UNKNOWN"
        status_counter[label] += 1

    donut_data = [{"name": k, "y": v} for k, v in status_counter.items()]
    cm_total = sum(status_counter.values())

    type_qs = (
        TrayCalibration.objects.filter(**tray_filter)
        .exclude(tray_type__isnull=True)
        .values("tray_type__tray_type")
        .annotate(total=Count("id"))
        .order_by("tray_type__tray_type")
    )
    type_donut = [{"name": t["tray_type__tray_type"], "y": t["total"]} for t in type_qs]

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

    months_labels = [
        f"{calendar.month_abbr[i]}{str(chart_year)[-2:]}" for i in range(1, 13)
    ]
    sched_counter = Counter()
    for t in TrayCalibration.objects.filter(**tray_filter):
        nd = t.next_cleaning_date
        if nd and nd.year == chart_year:
            sched_counter[nd.month] += 1
    scheduled_series = [sched_counter.get(i, 0) for i in range(1, 13)]

    cm_overdue = cm_due_soon = cm_scheduled = cm_no_plan = 0
    for t in TrayCalibration.objects.filter(**tray_filter):
        nd = t.next_cleaning_date
        if not nd or nd.year != chart_year or nd.month != chart_month:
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
        calibration_date__year=chart_year,
        calibration_date__month=chart_month,
    ).count()
    cm_approved = TrayCleaningRecord.objects.filter(
        **record_filter,
        calibration_date__year=chart_year,
        calibration_date__month=chart_month,
        is_approved=True,
    ).count()

    end_date_12 = today.replace(day=1)
    start_date_12 = end_date_12 - relativedelta(months=11)
    month_list = []
    cur = start_date_12
    while cur <= end_date_12:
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
            if start_date_12 <= key <= end_date_12:
                sched_12[(nd.year, nd.month)] += 1

    comp_qs = (
        TrayCleaningRecord.objects.filter(
            **record_filter,
            calibration_date__gte=start_date_12,
            calibration_date__lte=end_date_12 + relativedelta(months=1),
        )
        .annotate(m=TruncMonth("calibration_date"))
        .values("m")
        .annotate(total=Count("id"))
    )
    comp_map = {(q["m"].year, q["m"].month): q["total"] for q in comp_qs}

    scheduled_12_series = [sched_12.get((m.year, m.month), 0) for m in month_list]
    completed_12_series = [comp_map.get((m.year, m.month), 0) for m in month_list]

    issued_filter = dict(tray_filter)
    if start_date and end_date:
        issued_filter["date__gte"] = start_date
        issued_filter["date__lte"] = end_date
    # No date filter → include all stock records (all months / all days)

    if location_id:
        issued_filter["issued_location_id"] = location_id

    monthly_iss_rec = _aggregate_iss_rec_monthly(issued_filter)

    if start_date and end_date:
        same_month = (
            start_date.year == end_date.year and start_date.month == end_date.month
        )
        day_label_fmt = "%d" if same_month else "%d-%b"
    else:
        day_label_fmt = "%d-%b-%y"

    day_iss_rec = _aggregate_iss_rec_daily(issued_filter, day_label_fmt=day_label_fmt)
    monthly_iss_rec_total = _iss_rec_totals_from_filter(issued_filter)
    day_iss_rec_total = monthly_iss_rec_total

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
        "year": chart_year,
        "monthly_iss_rec": monthly_iss_rec,
        "day_iss_rec": day_iss_rec,
        "monthly_iss_rec_total": monthly_iss_rec_total,
        "day_iss_rec_total": day_iss_rec_total,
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
    stock_locations = StockLocation.objects.filter(
        **tray_filter, is_active=True
    ).order_by("location_name")

    context = {
        **kpi,
        "page_title": "Tray Calibration Dashboard",
        "stock_locations": stock_locations,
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
    start_date = request.GET.get("start_date")
    end_date = request.GET.get("end_date")
    location_id = (request.GET.get("location_id") or "").strip() or None

    if start_date and end_date:
        try:
            start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
            end_date = datetime.strptime(end_date, "%Y-%m-%d").date()
        except (ValueError, TypeError):
            return JsonResponse({"error": "Invalid date format"}, status=400)
    else:
        start_date = None
        end_date = None

    data = _get_chart_data(
        tray_filter, today, year, month, start_date, end_date, location_id
    )
    data["tray_list_url"] = reverse("tray_calibration_list")
    return JsonResponse(data)
