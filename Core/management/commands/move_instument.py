from django.core.management.base import BaseCommand
from Core.models import Instrument
from Accounts.models import Plant


class Command(BaseCommand):
    help = "Assign all existing instruments to a hardcoded plant"

    def handle(self, *args, **options):
        try:
            # 🔴 CHANGE THIS to your actual identifier
            plant = Plant.objects.get(code="034")
            # OR Plant.objects.get(name="K-Palayam")
            # OR Plant.objects.get(id=1)

        except Plant.DoesNotExist:
            self.stdout.write(
                self.style.ERROR("❌ Plant not found. Check plant code/name.")
            )
            return

        # Update only instruments without plant
        updated_count = Instrument.objects.filter(plant__isnull=True).update(
            plant=plant
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"✅ {updated_count} instruments assigned to plant '{plant}'"
            )
        )
