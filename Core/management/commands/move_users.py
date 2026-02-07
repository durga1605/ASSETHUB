from django.core.management.base import BaseCommand
from Core.models import UserNameMaster
from Accounts.models import Plant


class Command(BaseCommand):
    help = "Move UserNameMaster records to PGR plant"

    def add_arguments(self, parser):
        parser.add_argument("--user-id", type=str, help="Move ONE user (UUID)")
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        user_id = options.get("user_id")

        try:
            plant = Plant.objects.get(code="034")
        except Plant.DoesNotExist:
            self.stdout.write(self.style.ERROR("❌ Plant PGR not found"))
            return

        qs = UserNameMaster.objects.all()
        if user_id:
            qs = qs.filter(id=user_id)

        count = qs.count()
        if count == 0:
            self.stdout.write(self.style.WARNING("⚠️ No UserNameMaster records found"))
            return

        if dry_run:
            self.stdout.write(
                self.style.WARNING(f"🧪 DRY RUN: {count} UserNameMaster records → PGR")
            )
            return

        qs.update(plant=plant)
        self.stdout.write(
            self.style.SUCCESS(f"✅ {count} UserNameMaster records moved to PGR")
        )
