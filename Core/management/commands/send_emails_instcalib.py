from django.core.management.base import BaseCommand
from Core.trigger import send_daily_calibration_mails


class Command(BaseCommand):
    help = "Send daily calibration instrument alerts"

    def handle(self, *args, **kwargs):
        send_daily_calibration_mails()
        self.stdout.write(self.style.SUCCESS("Daily calibration mails sent"))
