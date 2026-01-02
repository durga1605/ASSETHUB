from django.core.management.base import BaseCommand
from ...trigger import send_weekly_completed_fmea_mails


class Command(BaseCommand):
    help = "Send weekly completed FMEA email reports"

    def handle(self, *args, **kwargs):
        send_weekly_completed_fmea_mails()
        self.stdout.write(self.style.SUCCESS("Weekly FMEA mails sent"))
