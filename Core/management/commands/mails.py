"""Django management command to send daily FMEA email reports."""

from django.core.management.base import BaseCommand

from ...trigger import send_daily_fmea_mails


class Command(BaseCommand):
    """Django management command to send daily FMEA email reports."""

    help = "Send daily FMEA email reports"

    def handle(self, *args, **kwargs):
        send_daily_fmea_mails()
        self.stdout.write(self.style.SUCCESS("Daily FMEA mails sent"))
