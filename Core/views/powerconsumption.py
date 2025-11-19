from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.utils.timezone import now
from django.db.models import Sum, Avg
from django.db.models.functions import ExtractHour
from datetime import timedelta
from ..models import Asset, PowerConsumptionLiveData
from django.utils import timezone


# ---------------------------------------------------------
# POWER DASHBOARD (REAL DATA ONLY)
# ---------------------------------------------------------
def power_dashboard(request):

    today = now().date()
    first_day_month = today.replace(day=1)
    prev_month = (first_day_month - timedelta(days=1)).replace(day=1)

    # Total usage today
    today_usage = (
        PowerConsumptionLiveData.objects.filter(timestamp__date=today).aggregate(
            total=Sum("power_kwh")
        )["total"]
        or 0
    )

    # Cost today
    current_cost = sum(
        rec.cost
        for rec in PowerConsumptionLiveData.objects.filter(timestamp__date=today)
    )

    # Previous month usage
    prev_month_usage = (
        PowerConsumptionLiveData.objects.filter(
            timestamp__date__gte=prev_month, timestamp__date__lt=first_day_month
        ).aggregate(total=Sum("power_kwh"))["total"]
        or 0
    )

    prev_month_cost = sum(
        rec.cost
        for rec in PowerConsumptionLiveData.objects.filter(
            timestamp__date__gte=prev_month, timestamp__date__lt=first_day_month
        )
    )

    total_usage = (
        PowerConsumptionLiveData.objects.aggregate(total=Sum("power_kwh"))["total"] or 0
    )

    # Machine widgets
    machines_data = []
    for machine in Asset.objects.all():

        today_stats = PowerConsumptionLiveData.objects.filter(
            asset=machine, timestamp__date=today
        ).aggregate(units=Sum("power_kwh"), avg=Avg("power_kwh"))

        today_cost = sum(
            rec.cost
            for rec in PowerConsumptionLiveData.objects.filter(
                asset=machine, timestamp__date=today
            )
        )

        machines_data.append(
            {
                "machine": machine,
                "today_usage": float(today_stats["units"] or 0),
                "today_cost": today_cost,
                "avg_power": float(today_stats["avg"] or 0),
                "power_range": f"{machine.min_power} - {machine.max_power} kW",
            }
        )

    context = {
        "today_usage": round(today_usage, 2),
        "previous_month_usage": round(prev_month_usage, 2),
        "current_cost": round(current_cost, 2),
        "previous_month_cost": round(prev_month_cost, 2),
        "forecasted_cost": round(today_usage * 30, 2),
        "total_usage": round(total_usage, 2),
        "usage_trend": round(
            today_usage - (prev_month_usage / 30 if prev_month_usage else 0), 2
        ),
        "cost_trend": round(
            current_cost - (prev_month_cost / 30 if prev_month_cost else 0), 2
        ),
        "machines_data": machines_data,
        "power_count": PowerConsumptionLiveData.objects.count(),
        "machine_count": Asset.objects.count(),
    }

    return render(request, "powerconsumption/power_dashboard.html", context)


# ---------------------------------------------------------
# LIVE CHART (REAL DATA ONLY)
# ---------------------------------------------------------
def live_chart_data(request):
    hours = int(request.GET.get("hours", 24))
    since_time = timezone.now() - timedelta(hours=hours)

    # Fetch live records within time window
    live_records = (
        PowerConsumptionLiveData.objects.filter(timestamp__gte=since_time)
        .select_related("asset")
        .order_by("timestamp")
    )

    machines_data = {}

    for record in live_records:
        machine = record.asset
        machine_id = machine.machine_id
        machine_type = machine.machine_type

        if machine_id not in machines_data:
            machines_data[machine_id] = {"machine_type": machine_type, "data": []}

        machines_data[machine_id]["data"].append(
            {
                "timestamp": record.timestamp.isoformat(),
                "power_kwh": float(record.power_kwh),
            }
        )

    return JsonResponse(machines_data)


# ---------------------------------------------------------
# MACHINE DETAIL PAGE
# ---------------------------------------------------------
def machine_power_detail(request, machine_id):

    machine = get_object_or_404(Asset, machine_id=machine_id)
    today = now().date()

    today_consumption = PowerConsumptionLiveData.objects.filter(
        asset=machine, timestamp__date=today
    ).aggregate(total=Sum("power_kwh"), avg=Avg("power_kwh"))

    yesterday = today - timedelta(days=1)
    yesterday_consumption = PowerConsumptionLiveData.objects.filter(
        asset=machine, timestamp__date=yesterday
    ).aggregate(total=Sum("power_kwh"))

    week_ago = today - timedelta(days=7)
    week_consumption = PowerConsumptionLiveData.objects.filter(
        asset=machine, timestamp__date__gte=week_ago
    ).aggregate(total=Sum("power_kwh"))

    first_day_month = today.replace(day=1)
    month_consumption = PowerConsumptionLiveData.objects.filter(
        asset=machine, timestamp__date__gte=first_day_month
    ).aggregate(total=Sum("power_kwh"))

    # cost calculations
    today_cost = sum(
        rec.cost
        for rec in PowerConsumptionLiveData.objects.filter(
            asset=machine, timestamp__date=today
        )
    )

    month_cost = sum(
        rec.cost
        for rec in PowerConsumptionLiveData.objects.filter(
            asset=machine, timestamp__date__gte=first_day_month
        )
    )

    # HOURLY DATA
    hourly_data = (
        PowerConsumptionLiveData.objects.filter(asset=machine, timestamp__date=today)
        .annotate(hour=ExtractHour("timestamp"))
        .values("hour")
        .annotate(power_kwh=Sum("power_kwh"))
        .order_by("hour")
    )

    hourly_data = [
        {"hour": f"{entry['hour']:02d}:00", "power_kwh": float(entry["power_kwh"])}
        for entry in hourly_data
    ]

    context = {
        "machine": machine,
        "today_units": float(today_consumption["total"] or 0),
        "today_avg_power": float(today_consumption["avg"] or 0),
        "yesterday_units": float(yesterday_consumption["total"] or 0),
        "week_units": float(week_consumption["total"] or 0),
        "month_units": float(month_consumption["total"] or 0),
        "today_cost": round(today_cost, 2),
        "month_cost": round(month_cost, 2),
        "hourly_data": hourly_data,
    }

    return render(request, "powerconsumption/machine_detail.html", context)


# ---------------------------------------------------------
# POWER API (FOR DATATABLE EXPORT)
# ---------------------------------------------------------
def power_consumption_api(request):

    if request.method == "GET":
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

    return JsonResponse({"error": "Method Not Allowed"}, status=405)


def download_power_report(request):
    """Download power consumption report - REAL DATA ONLY"""

    today = timezone.now().date()

    report_data = {
        "generated_at": timezone.now().isoformat(),
        "today_usage": float(
            PowerConsumptionLiveData.objects.filter(timestamp__date=today).aggregate(
                Sum("power_kwh")
            )["power_kwh__sum"]
            or 0
        ),
        "current_cost": sum(
            rec.cost
            for rec in PowerConsumptionLiveData.objects.filter(timestamp__date=today)
        ),
        "total_usage": float(
            PowerConsumptionLiveData.objects.aggregate(Sum("power_kwh"))[
                "power_kwh__sum"
            ]
            or 0
        ),
        "machines": [],
    }

    for machine in Asset.objects.all():
        machine_today_usage = (
            PowerConsumptionLiveData.objects.filter(
                asset=machine, timestamp__date=today
            ).aggregate(Sum("power_kwh"))["power_kwh__sum"]
            or 0
        )

        machine_today_cost = sum(
            rec.cost
            for rec in PowerConsumptionLiveData.objects.filter(
                asset=machine, timestamp__date=today
            )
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
        f'attachment; filename="power_report_{timezone.now().date()}.json"'
    )
    return response
