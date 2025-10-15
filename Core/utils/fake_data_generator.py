# Core/utils/fake_data_generator.py
from faker import Faker
from django.utils import timezone
from datetime import timedelta
import random
from ..models import Asset, PowerConsumptionLiveData

fake = Faker()

class FakeDataGenerator:

    @staticmethod
    def generate_machines(count=8):
        """Generate fake machines with realistic data"""
        machine_types = [
            {'type': 'Industrial Compressor', 'min': 15, 'max': 25, 'pattern': 'continuous'},
            {'type': 'Power Generator', 'min': 20, 'max': 35, 'pattern': 'peak'},
            {'type': 'Water Pump', 'min': 8, 'max': 15, 'pattern': 'continuous'},
            {'type': 'Mixer Machine', 'min': 10, 'max': 18, 'pattern': 'intermittent'},
            {'type': 'Conveyor System', 'min': 5, 'max': 12, 'pattern': 'continuous'},
            {'type': 'HVAC System', 'min': 12, 'max': 22, 'pattern': 'variable'},
            {'type': 'CNC Machine', 'min': 18, 'max': 28, 'pattern': 'intermittent'},
            {'type': 'Refrigeration Unit', 'min': 6, 'max': 14, 'pattern': 'continuous'},
        ]

        machines_created = []
        for i in range(min(count, len(machine_types))):
            machine_data = machine_types[i]

            machine, created = Asset.objects.get_or_create(
                machine_id=f"MACHINE_{i+1:03d}",
                defaults={
                    'machine_type': machine_data['type'],
                    'install_date': fake.date_between(start_date='-2y', end_date='today'),
                    'maint_date': fake.date_between(start_date='-30d', end_date='+30d'),
                    'maintenance_date': fake.date_between(start_date='+30d', end_date='+90d'),
                    'min_power': machine_data['min'],
                    'max_power': machine_data['max'],
                }
            )
            machines_created.append(machine)

        return machines_created

    @staticmethod
    def generate_power_consumption(days=30):
        """Generate realistic power consumption data"""
        machines = Asset.objects.all()
        if not machines:
            machines = FakeDataGenerator.generate_machines()

        # Clear existing data
        PowerConsumptionLiveData.objects.all().delete()

        total_records = 0
        end_time = timezone.now()
        start_time = end_time - timedelta(days=days)

        for machine in machines:
            current_time = start_time

            while current_time <= end_time:
                # Get machine pattern
                pattern = FakeDataGenerator._get_machine_pattern(machine.machine_type)

                # Generate power based on time and pattern
                power_kwh = FakeDataGenerator._calculate_power_consumption(
                    machine, current_time, pattern
                )

                # Generate dynamic pricing
                cost_per_unit = FakeDataGenerator._calculate_cost_per_unit(current_time)

                # Create consumption record
                PowerConsumptionLiveData.objects.create(
                    asset=machine,
                    power_kwh=power_kwh,
                    timestamp=current_time,
                    cost_per_unit=cost_per_unit
                )

                total_records += 1
                current_time += timedelta(hours=1)  # Hourly data

        return total_records

    @staticmethod
    def _get_machine_pattern(machine_type):
        """Define consumption patterns for different machine types"""
        patterns = {
            'Compressor': {'peak_hours': [8, 9, 10, 14, 15, 16], 'weekend_factor': 0.3, 'base_variation': 0.8},
            'Generator': {'peak_hours': [7, 8, 17, 18, 19], 'weekend_factor': 0.6, 'base_variation': 0.7},
            'Pump': {'peak_hours': [6, 7, 18, 19, 20], 'weekend_factor': 0.8, 'base_variation': 0.9},
            'Mixer': {'peak_hours': [9, 10, 11, 13, 14, 15], 'weekend_factor': 0.2, 'base_variation': 0.6},
            'Conveyor': {'peak_hours': [8, 9, 10, 11, 14, 15, 16], 'weekend_factor': 0.4, 'base_variation': 0.85},
            'HVAC': {'peak_hours': [12, 13, 14, 15, 16], 'weekend_factor': 0.7, 'base_variation': 0.75},
            'CNC': {'peak_hours': [8, 9, 10, 11, 14, 15, 16], 'weekend_factor': 0.1, 'base_variation': 0.5},
            'Refrigeration': {'peak_hours': list(range(24)), 'weekend_factor': 0.9, 'base_variation': 0.95},
        }

        # Find matching pattern
        for key, pattern in patterns.items():
            if key.lower() in machine_type.lower():
                return pattern

        # Default pattern
        return {'peak_hours': [9, 10, 11, 14, 15, 16], 'weekend_factor': 0.5, 'base_variation': 0.8}

    @staticmethod
    def _calculate_power_consumption(machine, timestamp, pattern):
        """Calculate realistic power consumption"""
        base_power = random.uniform(float(machine.min_power), float(machine.max_power))

        # Time of day factor
        if timestamp.hour in pattern['peak_hours']:
            time_factor = random.uniform(1.2, 1.5)
        elif timestamp.hour in [0, 1, 2, 3, 4, 5]:  # Late night
            time_factor = random.uniform(0.2, 0.4)
        else:
            time_factor = random.uniform(0.7, 1.0)

        # Weekend factor
        if timestamp.weekday() >= 5:  # Weekend
            time_factor *= pattern['weekend_factor']

        # Monthly seasonality (higher in summer/winter for HVAC, etc.)
        month = timestamp.month
        if 'HVAC' in machine.machine_type or 'Refrigeration' in machine.machine_type:
            # Higher consumption in extreme months
            season_factor = 0.8 + 0.4 * (abs(month - 7) / 6)  # Peak in July
        else:
            season_factor = 1.0

        # Random fluctuations
        random_factor = random.uniform(0.9, 1.1)

        # Maintenance events (random drops)
        if random.random() < 0.002:  # 0.2% chance
            time_factor *= 0.1

        # Calculate final power
        power_kwh = base_power * time_factor * season_factor * random_factor * pattern['base_variation']
        power_kwh = max(0.1, power_kwh)  # Ensure minimum power

        return round(power_kwh, 2)

    @staticmethod
    def _calculate_cost_per_unit(timestamp):
        """Calculate dynamic electricity pricing"""
        hour = timestamp.hour

        # Peak hours (more expensive)
        if hour in [17, 18, 19, 20]:
            return round(random.uniform(0.18, 0.25), 3)
        # Off-peak hours (cheaper)
        elif hour in [0, 1, 2, 3, 4, 5]:
            return round(random.uniform(0.08, 0.12), 3)
        # Standard hours
        else:
            return round(random.uniform(0.12, 0.16), 3)

    @staticmethod
    def ensure_data_exists():
        """Ensure we have data to work with"""
        if not Asset.objects.exists():
            FakeDataGenerator.generate_machines()
        if not PowerConsumptionLiveData.objects.exists():
            FakeDataGenerator.generate_power_consumption(days=7)
