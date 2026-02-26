from django.core.management.base import BaseCommand
from Core.models import MetallurgyTicket, MetallurgyReport, Plant


class Command(BaseCommand):
    help = "Move all metallurgy tickets and reports to plant code 123"

    def handle(self, *args, **options):
        try:
            target_plant = Plant.objects.get(code="123")
        except Plant.DoesNotExist:
            self.stdout.write(self.style.ERROR("Plant code 123 not found"))
            return

        tickets = MetallurgyTicket.objects.exclude(plant=target_plant)
        reports = MetallurgyReport.objects.exclude(plant=target_plant)

        ticket_count = tickets.count()
        report_count = reports.count()

        # Update tickets
        tickets.update(plant=target_plant)

        # Update reports
        reports.update(plant=target_plant)

        self.stdout.write(
            self.style.SUCCESS(
                f"Moved {ticket_count} tickets and {report_count} reports to plant 123"
            )
        )
