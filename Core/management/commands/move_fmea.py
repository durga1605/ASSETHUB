from django.core.management.base import BaseCommand
from Core.models import FMEAPart, FMEAHistory
from Accounts.models import Plant


class Command(BaseCommand):
    help = "Move all existing FMEA records to plant 034"

    def handle(self, *args, **options):
        try:
            # 🔴 HARD-CODED PLANT
            plant = Plant.objects.get(code="034")

        except Plant.DoesNotExist:
            self.stdout.write(
                self.style.ERROR("❌ Plant 034 not found. Check plant master.")
            )
            return

        # =====================================================
        # 1️⃣ Move FMEA PARTS
        # =====================================================
        parts_updated = FMEAPart.objects.filter(plant__isnull=True).update(plant=plant)

        # =====================================================
        # 2️⃣ Move FMEA HISTORY
        # =====================================================
        history_updated = FMEAHistory.objects.filter(plant__isnull=True).update(
            plant=plant
        )

        # =====================================================
        # 3️⃣ OPTIONAL (Recommended)
        # Sync history plant with its part plant
        # =====================================================
        synced_history = 0

        for history in FMEAHistory.objects.filter(part__plant__isnull=False):
            if history.plant != history.part.plant:
                history.plant = history.part.plant
                history.save(update_fields=["plant"])
                synced_history += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"""
✅ FMEA Parts moved: {parts_updated}
✅ FMEA History moved: {history_updated}
🔄 History synced with part plant: {synced_history}
🎯 All records assigned to plant '{plant}'
"""
            )
        )
