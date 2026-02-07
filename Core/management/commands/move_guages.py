from django.core.management.base import BaseCommand
from Core.models import GaugeMaster
from Accounts.models import Plant


class Command(BaseCommand):
    help = "Move GaugeMaster records to PGR plant"

    def add_arguments(self, parser):
        parser.add_argument("--gauge-id", type=str, help="Move ONE gauge (UUID)")
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        gauge_id = options.get("gauge_id")

        try:
            plant = Plant.objects.get(code="034")
        except Plant.DoesNotExist:
            self.stdout.write(self.style.ERROR("❌ Plant PGR not found"))
            return

        qs = GaugeMaster.objects.all()
        if gauge_id:
            qs = qs.filter(id=gauge_id)

        count = qs.count()
        if count == 0:
            self.stdout.write(self.style.WARNING("⚠️ No GaugeMaster records found"))
            return

        if dry_run:
            self.stdout.write(
                self.style.WARNING(f"🧪 DRY RUN: {count} GaugeMaster records → PGR")
            )
            return

        qs.update(plant=plant)
        self.stdout.write(
            self.style.SUCCESS(f"✅ {count} GaugeMaster records moved to PGR")
        )
