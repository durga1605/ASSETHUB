""" "Django management command to send weekly completed calibration email reports."""

from django.core.management.base import BaseCommand

from Core.trigger import send_weekly_completed_calibration_mails


class Command(BaseCommand):
    """Django management command to send weekly completed calibration email reports."""

    help = "Send weekly completed calibration mails"

    def handle(self, *args, **kwargs):
        send_weekly_completed_calibration_mails()
        self.stdout.write(self.style.SUCCESS("Weekly calibration mails sent"))
