"""Django management command to generate the monthly schedule for calibration."""

from datetime import date

from django.core.management.base import BaseCommand

from Core.utils.monthly_schedule import generate_monthly_schedule


class Command(BaseCommand):
    """Django management command to generate the monthly schedule for calibration."""

    help = "Generate calibration monthly schedule"

    def handle(self, *args, **kwargs):

        month_start = date.today().replace(day=1)

        generate_monthly_schedule(month_start)

        self.stdout.write(self.style.SUCCESS("Monthly schedule generated successfully"))
