from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.utils.timezone import now
from django.db.models import Sum, Avg, F
from django.utils import timezone
from datetime import timedelta, datetime
from calendar import monthrange
from ..models import Asset, PowerConsumptionLiveData


def power_dashboard(request):
    today = timezone.localdate()
    first_day_month = today.replace(day=1)
    prev_month_last_day = first_day_month - timedelta(days=1)
    prev_month_first_day = prev_month_last_day.replace(day=1)
    days_in_month = monthrange(today.year, today.month)[1]

    # Aggregates
    today_qs = PowerConsumptionLiveData.objects.filter(timestamp__date=today)
    prev_month_qs = PowerConsumptionLiveData.objects.filter(
        timestamp__date__gte=prev_month_first_day,
        timestamp__date__lte=prev_month_last_day,
    )
    total_qs = PowerConsumptionLiveData.objects.all()

    # Summaries
    today_usage = today_qs.aggregate(total=Sum("power_kwh"))["total"] or 0
    prev_month_usage = prev_month_qs.aggregate(total=Sum("power_kwh"))["total"] or 0
    total_usage = total_qs.aggregate(total=Sum("power_kwh"))["total"] or 0

    # Costs using F expressions (cost_per_unit * power_kwh)
    today_cost = (
        today_qs.aggregate(total=Sum(F("power_kwh") * F("cost_per_unit")))["total"] or 0
    )
    prev_month_cost = (
        prev_month_qs.aggregate(total=Sum(F("power_kwh") * F("cost_per_unit")))["total"]
        or 0
    )

    # Per-machine stats
    machines_data = []
    for machine in Asset.objects.all():
        machine_qs = today_qs.filter(asset=machine)
        machine_today_usage = machine_qs.aggregate(total=Sum("power_kwh"))["total"] or 0
        machine_today_cost = (
            machine_qs.aggregate(total=Sum(F("power_kwh") * F("cost_per_unit")))[
                "total"
            ]
            or 0
        )
        machine_avg_power = machine_qs.aggregate(avg=Avg("power_kwh"))["avg"] or 0

        machines_data.append(
            {
                "machine": machine,
                "today_usage": float(machine_today_usage),
                "today_cost": float(machine_today_cost),
                "avg_power": float(machine_avg_power),
                "power_range": f"{machine.min_power} - {machine.max_power} kW",
            }
        )

    # Trend calculations
    usage_trend = today_usage - (
        prev_month_usage / days_in_month if prev_month_usage else 0
    )
    cost_trend = today_cost - (
        prev_month_cost / days_in_month if prev_month_cost else 0
    )

    context = {
        "today_usage": round(today_usage, 2),
        "previous_month_usage": round(prev_month_usage, 2),
        "current_cost": round(today_cost, 2),
        "previous_month_cost": round(prev_month_cost, 2),
        "forecasted_cost": round(today_usage * days_in_month, 2),
        "total_usage": round(total_usage, 2),
        "usage_trend": round(usage_trend, 2),
        "cost_trend": round(cost_trend, 2),
        "machines_data": machines_data,
        "power_count": PowerConsumptionLiveData.objects.count(),
        "machine_count": Asset.objects.count(),
    }

    return render(request, "powerconsumption/power_dashboard.html", context)


def live_chart_data(request):
    hours = int(request.GET.get("hours", 24))
    since_time = timezone.now() - timedelta(hours=hours)

    machines_data = {}

    for machine in Asset.objects.all():
        qs = PowerConsumptionLiveData.objects.filter(
            asset=machine, timestamp__gte=since_time
        ).order_by("timestamp")
        data = []

        # Fill 0 for missing hours to keep chart smooth
        for i in range(hours):
            t = timezone.now() - timedelta(hours=(hours - i))
            record = qs.filter(timestamp__hour=t.hour, timestamp__date=t.date()).first()
            power = float(record.power_kwh) if record else 0
            data.append({"timestamp": t.isoformat(), "power_kwh": power})

        machines_data[machine.machine_id] = {
            "machine_type": machine.machine_type,
            "data": data,
        }

    return JsonResponse(machines_data)


def usage_data(request):
    granularity = request.GET.get("granularity", "day")
    start_date = request.GET.get("start_date")
    end_date = request.GET.get("end_date")
    start_obj = datetime.strptime(start_date, "%Y-%m-%d").date()
    end_obj = datetime.strptime(end_date, "%Y-%m-%d").date()

    labels = []
    series = {}

    for machine in Asset.objects.all():
        series[machine.machine_id] = []

    delta = timedelta(days=1)
    cursor = start_obj

    while cursor <= end_obj:
        labels.append(cursor.strftime("%d/%m/%Y"))
        for machine in Asset.objects.all():
            total = (
                PowerConsumptionLiveData.objects.filter(
                    asset=machine, timestamp__date=cursor
                ).aggregate(total=Sum("power_kwh"))["total"]
                or 0
            )
            series[machine.machine_id].append(float(total))
        cursor += delta

    return JsonResponse({"labels": labels, "series": series})


def machine_power_detail(request, machine_id):
    machine = get_object_or_404(Asset, machine_id=machine_id)
    today = timezone.localdate()
    start_month = today.replace(day=1)
    start_week = today - timedelta(days=today.weekday())

    # --- Today stats ---
    today_qs = PowerConsumptionLiveData.objects.filter(
        asset=machine, timestamp__date=today
    )
    today_units = today_qs.aggregate(total=Sum("power_kwh"))["total"] or 0
    today_cost = (
        today_qs.aggregate(total=Sum(F("power_kwh") * F("cost_per_unit")))["total"] or 0
    )
    today_avg_power = today_qs.aggregate(avg=Avg("power_kwh"))["avg"] or 0

    # --- Week & Month ---
    week_units = (
        PowerConsumptionLiveData.objects.filter(
            asset=machine, timestamp__date__gte=start_week, timestamp__date__lte=today
        ).aggregate(total=Sum("power_kwh"))["total"]
        or 0
    )
    month_qs = PowerConsumptionLiveData.objects.filter(
        asset=machine, timestamp__date__gte=start_month, timestamp__date__lte=today
    )
    month_units = month_qs.aggregate(total=Sum("power_kwh"))["total"] or 0
    month_cost = (
        month_qs.aggregate(total=Sum(F("power_kwh") * F("cost_per_unit")))["total"] or 0
    )

    # --- Usage range ---
    usage_start = request.GET.get("usage_start", str(start_month))
    usage_end = request.GET.get("usage_end", str(today))
    start_date_obj = datetime.strptime(usage_start, "%Y-%m-%d").date()
    end_date_obj = datetime.strptime(usage_end, "%Y-%m-%d").date()
    usage_qs = PowerConsumptionLiveData.objects.filter(
        asset=machine,
        timestamp__date__gte=start_date_obj,
        timestamp__date__lte=end_date_obj,
    )

    total_usage = usage_qs.aggregate(total=Sum("power_kwh"))["total"] or 0

    # --- Usage chart ---
    granularity = request.GET.get("granularity", "day")
    usage_chart_data = []

    if granularity == "hour":
        for hr in range(24):
            total = (
                usage_qs.filter(timestamp__hour=hr).aggregate(total=Sum("power_kwh"))[
                    "total"
                ]
                or 0
            )
            usage_chart_data.append({"label": f"{hr}:00", "value": float(total)})
    elif granularity == "day":
        cursor = start_date_obj
        while cursor <= end_date_obj:
            total = (
                usage_qs.filter(timestamp__date=cursor).aggregate(
                    total=Sum("power_kwh")
                )["total"]
                or 0
            )
            usage_chart_data.append(
                {"date": cursor.strftime("%d/%m/%Y"), "value": float(total)}
            )

            cursor += timedelta(days=1)
    elif granularity == "month":
        month_map = {}
        for rec in usage_qs:
            key = rec.timestamp.strftime("%b %Y")
            month_map[key] = month_map.get(key, 0) + rec.power_kwh
        usage_chart_data = [
            {"label": k, "value": float(v)} for k, v in month_map.items()
        ]

    # --- Running hours ---
    run_start = request.GET.get("run_start", str(start_month))
    run_end = request.GET.get("run_end", str(today))
    run_start_obj = datetime.strptime(run_start, "%Y-%m-%d").date()
    run_end_obj = datetime.strptime(run_end, "%Y-%m-%d").date()
    run_qs = PowerConsumptionLiveData.objects.filter(
        asset=machine,
        timestamp__date__gte=run_start_obj,
        timestamp__date__lte=run_end_obj,
    )
    total_running_hours = run_qs.aggregate(total=Sum("running_hours"))["total"] or 0
    days = int(total_running_hours // 24)
    hours = int(total_running_hours % 24)
    minutes = int((total_running_hours * 60) % 60)
    running_hours_str = f"{days}d {hours}h {minutes}m"

    # --- Running hours chart data ---
    running_hours_data = []
    cursor = run_start_obj
    while cursor <= run_end_obj:
        total = (
            run_qs.filter(timestamp__date=cursor).aggregate(total=Sum("running_hours"))[
                "total"
            ]
            or 0
        )
        running_hours_data.append(
            {"date": cursor.strftime("%d/%m/%Y"), "hours": float(total)}
        )
        cursor += timedelta(days=1)
    hourly_data = []

    for hr in range(24):
        total = (
            today_qs.filter(timestamp__hour=hr).aggregate(total=Sum("power_kwh"))[
                "total"
            ]
            or 0
        )
        hourly_data.append({"hour": f"{hr:02d}:00", "power_kwh": float(total)})

        context = {
            "machine": machine,
            "today_units": float(today_units),
            "today_avg_power": float(today_avg_power),
            "today_cost": float(today_cost),
            "week_units": float(week_units),
            "month_units": float(month_units),
            "month_cost": float(month_cost),
            "usage_start": usage_start,
            "usage_end": usage_end,
            "total_usage": float(total_usage),
            "granularity": granularity,
            "usage_chart_data": usage_chart_data,
            "run_start": run_start,
            "run_end": run_end,
            "total_running_hours": running_hours_str,
            "running_hours_data": running_hours_data,
            "hourly_data": hourly_data,
        }

    return render(request, "powerconsumption/machine_detail.html", context)


def power_consumption_api(request):
    if request.method != "GET":
        return JsonResponse({"error": "Method Not Allowed"}, status=405)

    machine_id = request.GET.get("machine_id")
    start_date = request.GET.get("start_date")
    end_date = request.GET.get("end_date")
    limit = int(request.GET.get("limit", 50))

    qs = PowerConsumptionLiveData.objects.all()
    if machine_id:
        qs = qs.filter(asset__machine_id=machine_id)
    if start_date:
        qs = qs.filter(timestamp__date__gte=start_date)
    if end_date:
        qs = qs.filter(timestamp__date__lte=end_date)

    data = list(
        qs.values(
            "asset__machine_id",
            "asset__machine_type",
            "power_kwh",
            "timestamp",
            "cost_per_unit",
        )[:limit]
    )

    return JsonResponse({"data": data})


def download_power_report(request):
    today = timezone.localdate()
    today_qs = PowerConsumptionLiveData.objects.filter(timestamp__date=today)
    total_usage = today_qs.aggregate(total=Sum("power_kwh"))["total"] or 0
    total_cost = (
        today_qs.aggregate(total=Sum(F("power_kwh") * F("cost_per_unit")))["total"] or 0
    )

    report_data = {
        "generated_at": timezone.now().isoformat(),
        "today_usage": float(total_usage),
        "current_cost": float(total_cost),
        "total_usage": float(
            PowerConsumptionLiveData.objects.aggregate(total=Sum("power_kwh"))["total"]
            or 0
        ),
        "machines": [],
    }

    for machine in Asset.objects.all():
        machine_qs = today_qs.filter(asset=machine)
        machine_today_usage = machine_qs.aggregate(total=Sum("power_kwh"))["total"] or 0
        machine_today_cost = (
            machine_qs.aggregate(total=Sum(F("power_kwh") * F("cost_per_unit")))[
                "total"
            ]
            or 0
        )

        report_data["machines"].append(
            {
                "machine_id": machine.machine_id,
                "machine_type": machine.machine_type,
                "today_usage": float(machine_today_usage),
                "today_cost": round(machine_today_cost, 2),
                "power_range": f"{machine.min_power}-{machine.max_power} kW",
            }
        )

    response = JsonResponse(report_data)
    response["Content-Disposition"] = (
        f'attachment; filename="power_report_{today}.json"'
    )
    return response


def machine_overview(request):
    today = timezone.localdate()
    machines_data = []

    today_qs = PowerConsumptionLiveData.objects.filter(timestamp__date=today)

    for machine in Asset.objects.all():
        machine_qs = today_qs.filter(asset=machine)
        machine_today_usage = machine_qs.aggregate(total=Sum("power_kwh"))["total"] or 0
        machine_today_cost = (
            machine_qs.aggregate(total=Sum(F("power_kwh") * F("cost_per_unit")))[
                "total"
            ]
            or 0
        )
        machine_avg_power = machine_qs.aggregate(avg=Avg("power_kwh"))["avg"] or 0

        machines_data.append(
            {
                "machine": machine,
                "today_usage": float(machine_today_usage),
                "today_cost": float(machine_today_cost),
                "avg_power": float(machine_avg_power),
                "power_range": f"{machine.min_power} - {machine.max_power} kW",
            }
        )

    return render(
        request,
        "powerconsumption/machine_overview.html",
        {"machines_data": machines_data},
    )
