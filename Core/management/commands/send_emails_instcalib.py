"""Django management command to send daily calibration instrument alerts."""

from django.core.management.base import BaseCommand

from Core.trigger import send_daily_calibration_mails


class Command(BaseCommand):
    """Django management command to send daily calibration instrument alerts."""

    help = "Send daily calibration instrument alerts"

    def handle(self, *args, **kwargs):
        send_daily_calibration_mails()
        self.stdout.write(self.style.SUCCESS("Daily calibration mails sent"))
