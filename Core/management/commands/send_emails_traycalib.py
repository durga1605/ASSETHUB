"""Django management command to send daily tray calibration alerts."""

from django.core.management.base import BaseCommand

from Core.trigger import send_daily_tray_calibration_mails


class Command(BaseCommand):
    """Django management command to send daily tray calibration alerts."""

    help = "Send daily tray calibration alerts"

    def handle(self, *args, **kwargs):
        send_daily_tray_calibration_mails()
        self.stdout.write(self.style.SUCCESS("Daily tray calibration mails sent"))
