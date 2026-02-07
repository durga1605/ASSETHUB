from django.core.management.base import BaseCommand
from Core.models import InstrumentMaster
from Accounts.models import Plant


class Command(BaseCommand):
    help = "Move InstrumentMaster records to PGR plant"

    def add_arguments(self, parser):
        parser.add_argument("--instrument-id", type=str, help="Move ONE instrument")
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        instrument_id = options.get("instrument_id")

        try:
            plant = Plant.objects.get(code="034")
        except Plant.DoesNotExist:
            self.stdout.write(self.style.ERROR("❌ Plant PGR not found"))
            return

        qs = InstrumentMaster.objects.all()
        if instrument_id:
            qs = qs.filter(instrument_id=instrument_id)

        count = qs.count()
        if count == 0:
            self.stdout.write(self.style.WARNING("⚠️ No InstrumentMaster records found"))
            return

        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    f"🧪 DRY RUN: {count} InstrumentMaster records → PGR"
                )
            )
            return

        qs.update(plant=plant)
        self.stdout.write(
            self.style.SUCCESS(f"✅ {count} InstrumentMaster records moved to PGR")
        )
