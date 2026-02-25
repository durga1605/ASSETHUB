from django.core.management.base import BaseCommand
from Accounts.models import Plant
from Core.models import (
    MachineMaster,
    MachineMasterDetail,
    MachineDocument,
    MachineFieldMaster,
)


class Command(BaseCommand):
    help = "Move all machine-related records to Plant 002"

    def handle(self, *args, **options):

        try:
            plant = Plant.objects.get(code="002")
        except Plant.DoesNotExist:
            self.stdout.write(self.style.ERROR("❌ Plant with code 002 not found."))
            return

        # ======================================================
        # 1️⃣ MachineMaster
        # ======================================================
        masters_updated = MachineMaster.objects.filter(plant__isnull=True).update(
            plant=plant
        )

        # ======================================================
        # 2️⃣ MachineMasterDetail
        # ======================================================
        details_updated = MachineMasterDetail.objects.filter(plant__isnull=True).update(
            plant=plant
        )

        # ======================================================
        # 3️⃣ MachineDocument
        # ======================================================
        documents_updated = MachineDocument.objects.filter(plant__isnull=True).update(
            plant=plant
        )

        # ======================================================
        # 4️⃣ MachineFieldMaster
        # ======================================================
        fields_updated = MachineFieldMaster.objects.filter(plant__isnull=True).update(
            plant=plant
        )

        # ======================================================
        # 5️⃣ Safety Sync (Optional but Recommended)
        # Ensure details & documents plant matches master plant
        # ======================================================
        sync_count = 0

        for master in MachineMaster.objects.filter(plant=plant):
            MachineMasterDetail.objects.filter(master=master).update(plant=plant)

            MachineDocument.objects.filter(master=master).update(plant=plant)

            sync_count += 1

        # ======================================================
        # FINAL OUTPUT
        # ======================================================
        self.stdout.write(
            self.style.SUCCESS(
                f"""
✅ MachineMaster updated: {masters_updated}
✅ MachineMasterDetail updated: {details_updated}
✅ MachineDocument updated: {documents_updated}
✅ MachineFieldMaster updated: {fields_updated}
🔄 Synced child records: {sync_count}
🎯 All machine data moved to plant 002
"""
            )
        )
