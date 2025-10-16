from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponse
from django.utils import timezone
from django.db.models import Sum,Avg
from django.contrib import messages
import csv
from datetime import timedelta
from ..models import Asset, PowerConsumptionLiveData
from ..utils.power_calculations import PowerConsumptionCalculator
from ..utils.fake_data_generator import FakeDataGenerator

def power_dashboard(request):
    """Main power consumption dashboard"""
    calculator = PowerConsumptionCalculator()
    calculator.ensure_data_exists()

    # Get main metrics
    today_usage = calculator.get_today_usage()
    previous_month_usage = calculator.get_previous_month_usage()
    current_cost = calculator.get_current_cost()
    previous_month_cost = calculator.get_previous_month_cost()
    forecasted_cost = calculator.get_forecasted_cost()
    total_usage = calculator.get_total_usage()

    # Calculate trends
    usage_trend = today_usage - (previous_month_usage / 30) if previous_month_usage else 0
    cost_trend = current_cost - (previous_month_cost / 30) if previous_month_cost else 0

    # Get machine data
    machines_data = []
    machines = Asset.objects.all()

    for machine in machines:
        machine_stats = calculator.get_machine_stats(machine.machine_id)

        machines_data.append({
            'machine': machine,
            'today_usage': float(machine_stats['today_units']),
            'today_cost': float(machine_stats['today_cost']),
            'avg_power': float(machine_stats['avg_power']),
            'power_range': f"{machine.min_power} - {machine.max_power} kW"
        })

    context = {
        # Main metrics
        'today_usage': round(today_usage, 2),
        'previous_month_usage': round(previous_month_usage, 2),
        'current_cost': round(current_cost, 2),
        'previous_month_cost': round(previous_month_cost, 2),
        'forecasted_cost': round(forecasted_cost, 2),
        'total_usage': round(total_usage, 2),

        # Trends
        'usage_trend': round(usage_trend, 2),
        'cost_trend': round(cost_trend, 2),
        'usage_trend_percentage': round((usage_trend / (previous_month_usage / 30)) * 100, 1) if previous_month_usage else 0,
        'cost_trend_percentage': round((cost_trend / (previous_month_cost / 30)) * 100, 1) if previous_month_cost else 0,

        # Machine data
        'machines': machines,
        'machines_data': machines_data,

        # Counts for display
        'power_count': PowerConsumptionLiveData.objects.count(),
        'machine_count': machines.count(),
    }

    return render(request, 'powerconsumption/power_dashboard.html', context)

def live_chart_data(request):
    """API endpoint for live chart data"""
    try:
        hours = int(request.GET.get('hours', 24))
        calculator = PowerConsumptionCalculator()
        chart_data = calculator.get_live_chart_data(hours)
        return JsonResponse(chart_data)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

def machine_power_detail(request, machine_id):
    """Detailed view for individual machine"""
    calculator = PowerConsumptionCalculator()
    calculator.ensure_data_exists()

    machine = get_object_or_404(Asset, machine_id=machine_id)
    today = timezone.now().date()

    # Get consumption data for different time periods
    today_consumption = PowerConsumptionLiveData.objects.filter(
        asset=machine,
        timestamp__date=today
    ).aggregate(
        total_units=Sum('power_kwh'),
        avg_power=Avg('power_kwh')
    )

    yesterday = today - timedelta(days=1)
    yesterday_consumption = PowerConsumptionLiveData.objects.filter(
        asset=machine,
        timestamp__date=yesterday
    ).aggregate(total_units=Sum('power_kwh'))

    # This week data
    week_ago = today - timedelta(days=7)
    week_consumption = PowerConsumptionLiveData.objects.filter(
        asset=machine,
        timestamp__date__gte=week_ago
    ).aggregate(total_units=Sum('power_kwh'))

    # Monthly data
    first_day_month = today.replace(day=1)
    month_consumption = PowerConsumptionLiveData.objects.filter(
        asset=machine,
        timestamp__date__gte=first_day_month
    ).aggregate(total_units=Sum('power_kwh'))

    # Calculate costs
    today_data = PowerConsumptionLiveData.objects.filter(asset=machine, timestamp__date=today)
    today_cost = sum(consumption.cost for consumption in today_data)

    month_data = PowerConsumptionLiveData.objects.filter(asset=machine, timestamp__date__gte=first_day_month)
    month_cost = sum(consumption.cost for consumption in month_data)

    # Get hourly data for chart
    hourly_data = []
    for hour in range(24):
        hour_start = timezone.now().replace(hour=hour, minute=0, second=0, microsecond=0)
        hour_end = hour_start + timedelta(hours=1)

        hour_consumption = PowerConsumptionLiveData.objects.filter(
            asset=machine,
            timestamp__range=[hour_start, hour_end]
        ).aggregate(total_units=Sum('power_kwh'))

        hourly_data.append({
            'hour': f"{hour:02d}:00",
            'power_kwh': float(hour_consumption['total_units'] or 0)
        })

    context = {
        'machine': machine,
        'today_units': float(today_consumption['total_units'] or 0),
        'today_avg_power': float(today_consumption['avg_power'] or 0),
        'yesterday_units': float(yesterday_consumption['total_units'] or 0),
        'week_units': float(week_consumption['total_units'] or 0),
        'month_units': float(month_consumption['total_units'] or 0),
        'today_cost': round(today_cost, 2),
        'month_cost': round(month_cost, 2),
        'hourly_data': hourly_data,
    }

    return render(request, 'powerconsumption/machine_detail.html', context)

def generate_fake_data(request):
    """Generate fake data"""
    try:
        # Generate machines if none exist
        if not Asset.objects.exists():
            FakeDataGenerator.generate_machines()

        # Generate power consumption data
        records_created = FakeDataGenerator.generate_power_consumption(days=30)

        messages.success(
            request,
            f"✅ Successfully generated data! Created {records_created} power consumption records."
        )
    except Exception as e:
        messages.error(request, f"❌ Error generating data: {str(e)}")

    return redirect('power_dashboard')

def quick_generate_data(request):
    """Quick data generation for immediate testing"""
    try:
        FakeDataGenerator.ensure_data_exists()
        messages.success(request, "✅ Data generated successfully! Dashboard is now populated.")
    except Exception as e:
        messages.error(request, f"❌ Error: {str(e)}")

    return redirect('power_dashboard')

def download_power_report(request):
    """Download power consumption report"""
    calculator = PowerConsumptionCalculator()
    calculator.ensure_data_exists()

    report_data = {
        'generated_at': timezone.now().isoformat(),
        'today_usage': calculator.get_today_usage(),
        'current_cost': calculator.get_current_cost(),
        'forecasted_cost': calculator.get_forecasted_cost(),
        'total_usage': calculator.get_total_usage(),
        'machines': []
    }

    for machine in Asset.objects.all():
        machine_stats = calculator.get_machine_stats(machine.machine_id)

        report_data['machines'].append({
            'machine_id': machine.machine_id,
            'machine_type': machine.machine_type,
            'today_usage': machine_stats['today_units'],
            'today_cost': machine_stats['today_cost'],
            'power_range': f"{machine.min_power}-{machine.max_power} kW"
        })

    response = JsonResponse(report_data)
    response['Content-Disposition'] = f'attachment; filename="power_report_{timezone.now().date()}.json"'
    return response

def power_consumption_api(request):
    """API endpoint for power consumption data"""
    if request.method == 'GET':
        machine_id = request.GET.get('machine_id')
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')
        limit = int(request.GET.get('limit', 50))

        queryset = PowerConsumptionLiveData.objects.all()

        if machine_id:
            queryset = queryset.filter(asset__machine_id=machine_id)
        if start_date:
            queryset = queryset.filter(timestamp__date__gte=start_date)
        if end_date:
            queryset = queryset.filter(timestamp__date__lte=end_date)

        data = list(queryset.values(
            'asset__machine_id',
            'asset__machine_type',
            'power_kwh',
            'timestamp',
            'cost_per_unit'
        )[:limit])

        return JsonResponse({'data': data})

    return JsonResponse({'error': 'Method not allowed'}, status=405)
