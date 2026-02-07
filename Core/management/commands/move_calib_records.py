from django.core.management.base import BaseCommand
from Core.models import CalibrationRecord
from Accounts.models import Plant


class Command(BaseCommand):
    help = "Move all existing Calibration Records to PGR plant"

    def handle(self, *args, **options):
        try:
            # 🔴 HARD-CODED PLANT
            plant = Plant.objects.get(code="034")
            # or Plant.objects.get(name="Pongalur")
            # or Plant.objects.get(id=3)

        except Plant.DoesNotExist:
            self.stdout.write(
                self.style.ERROR("❌ Plant PGR not found. Check plant master.")
            )
            return

        # Update only records where plant is NULL
        updated_count = CalibrationRecord.objects.filter(plant__isnull=True).update(
            plant=plant
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"✅ {updated_count} calibration records moved to plant '{plant}'"
            )
        )
