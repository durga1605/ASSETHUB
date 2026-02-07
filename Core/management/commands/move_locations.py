from django.core.management.base import BaseCommand
from Core.models import LocationMaster
from Accounts.models import Plant  # adjust if Plant is in Core


class Command(BaseCommand):
    help = "Assign LocationMaster records to PGR plant"

    def add_arguments(self, parser):
        parser.add_argument(
            "--location-id",
            type=str,
            help="Move only ONE LocationMaster (UUID) for testing",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Test without saving",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        location_id = options.get("location_id")

        try:
            plant = Plant.objects.get(code="034")  # 🔴 hardcoded
        except Plant.DoesNotExist:
            self.stdout.write(self.style.ERROR("❌ Plant PGR not found"))
            return

        queryset = LocationMaster.objects.all()

        # 🔹 Test with one record
        if location_id:
            queryset = queryset.filter(id=location_id)

        count = queryset.count()

        if count == 0:
            self.stdout.write(self.style.WARNING("⚠️ No LocationMaster records found"))
            return

        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    f"🧪 DRY RUN: {count} LocationMaster records would be moved to {plant}"
                )
            )
            return

        queryset.update(plant=plant)

        self.stdout.write(
            self.style.SUCCESS(
                f"✅ {count} LocationMaster records moved to plant '{plant}'"
            )
        )
