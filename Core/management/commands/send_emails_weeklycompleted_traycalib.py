"""Django management command to send weekly tray calibration completed alerts."""

from django.core.management.base import BaseCommand

from Core.trigger import send_weekly_completed_tray_calibration_mails


class Command(BaseCommand):
    """Django management command to send weekly tray calibration completed alerts."""

    help = "Send weekly tray calibration completed alerts"

    def handle(self, *args, **kwargs):
        send_weekly_completed_tray_calibration_mails()
        self.stdout.write(
            self.style.SUCCESS("Weekly tray calibration completed mails sent")
        )
