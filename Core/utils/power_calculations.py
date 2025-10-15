# Core/utils/power_calculator.py
from django.utils import timezone
from datetime import timedelta
from django.db.models import Sum, Avg
from ..models import Asset, PowerConsumptionLiveData
from ..utils.fake_data_generator import FakeDataGenerator

class PowerConsumptionCalculator:

    @staticmethod
    def ensure_data_exists():
        """Ensure we have data to work with"""
        FakeDataGenerator.ensure_data_exists()

    @staticmethod
    def get_today_usage():
        PowerConsumptionCalculator.ensure_data_exists()
        today = timezone.now().date()
        today_data = PowerConsumptionLiveData.objects.filter(
            timestamp__date=today
        ).aggregate(total_units=Sum('power_kwh'))
        return float(today_data['total_units'] or 0)

    @staticmethod
    def get_previous_month_usage():
        PowerConsumptionCalculator.ensure_data_exists()
        today = timezone.now().date()
        first_day_prev_month = today.replace(day=1) - timedelta(days=1)
        first_day_prev_month = first_day_prev_month.replace(day=1)
        last_day_prev_month = today.replace(day=1) - timedelta(days=1)

        prev_month_data = PowerConsumptionLiveData.objects.filter(
            timestamp__date__range=[first_day_prev_month, last_day_prev_month]
        ).aggregate(total_units=Sum('power_kwh'))
        return float(prev_month_data['total_units'] or 0)

    @staticmethod
    def get_current_cost():
        PowerConsumptionCalculator.ensure_data_exists()
        today = timezone.now().date()
        today_data = PowerConsumptionLiveData.objects.filter(timestamp__date=today)
        total_cost = sum(consumption.cost for consumption in today_data)
        return total_cost

    @staticmethod
    def get_previous_month_cost():
        PowerConsumptionCalculator.ensure_data_exists()
        today = timezone.now().date()
        first_day_prev_month = today.replace(day=1) - timedelta(days=1)
        first_day_prev_month = first_day_prev_month.replace(day=1)
        last_day_prev_month = today.replace(day=1) - timedelta(days=1)

        prev_month_data = PowerConsumptionLiveData.objects.filter(
            timestamp__date__range=[first_day_prev_month, last_day_prev_month]
        )
        total_cost = sum(consumption.cost for consumption in prev_month_data)
        return total_cost

    @staticmethod
    def get_forecasted_cost():
        today = timezone.now().date()
        current_month = today.replace(day=1)
        next_month = (today.replace(day=28) + timedelta(days=4)).replace(day=1)
        days_in_month = (next_month - current_month).days
        days_passed = today.day

        if days_passed == 0:
            return 0

        current_cost = PowerConsumptionCalculator.get_current_cost()
        daily_avg = current_cost / days_passed
        forecasted = daily_avg * days_in_month
        return forecasted

    @staticmethod
    def get_total_usage():
        PowerConsumptionCalculator.ensure_data_exists()
        total_data = PowerConsumptionLiveData.objects.aggregate(total_units=Sum('power_kwh'))
        return float(total_data['total_units'] or 0)

    @staticmethod
    def get_live_chart_data(hours=24):
        PowerConsumptionCalculator.ensure_data_exists()

        end_time = timezone.now()
        start_time = end_time - timedelta(hours=hours)

        machines = Asset.objects.all()
        chart_data = {}

        for machine in machines:
            consumption_data = PowerConsumptionLiveData.objects.filter(
                asset=machine,
                timestamp__range=[start_time, end_time]
            ).order_by('timestamp')

            chart_data[machine.machine_id] = {
                'data': [
                    {
                        'timestamp': cons.timestamp.isoformat(),
                        'power_kwh': float(cons.power_kwh),
                        'cost': float(cons.cost)
                    } for cons in consumption_data
                ],
                'machine_type': machine.machine_type
            }

        return chart_data

    @staticmethod
    def get_machine_stats(machine_id):
        """Get statistics for a specific machine"""
        machine = Asset.objects.get(machine_id=machine_id)
        today = timezone.now().date()

        stats = {
            'today_units': PowerConsumptionLiveData.objects.filter(
                asset=machine, timestamp__date=today
            ).aggregate(total=Sum('power_kwh'))['total'] or 0,
            'today_cost': sum(
                cons.cost for cons in
                PowerConsumptionLiveData.objects.filter(asset=machine, timestamp__date=today)
            ),
            'avg_power': PowerConsumptionLiveData.objects.filter(
                asset=machine, timestamp__date=today
            ).aggregate(avg=Avg('power_kwh'))['avg'] or 0,
        }

        return stats
