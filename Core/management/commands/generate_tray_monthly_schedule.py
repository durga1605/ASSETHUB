"""Django management command to generate the monthly tray calibration schedule."""

from datetime import date

from django.core.management.base import BaseCommand

from Core.utils.tray_monthly_schedule import generate_tray_monthly_schedule


class Command(BaseCommand):
    """Generate TrayMonthPlan + TrayMonthCount rows for the current month."""

    help = "Generate tray calibration monthly schedule (run via cron on the 1st of each month)"

    def add_arguments(self, parser):
        parser.add_argument(
            "--month",
            type=str,
            default=None,
            help="Override month to process (format: YYYY-MM-DD, must be first of month). "
            "Defaults to first day of the current month.",
        )

    def handle(self, *args, **options):
        raw = options.get("month")
        if raw:
            try:
                from datetime import datetime

                month_start = datetime.strptime(raw, "%Y-%m-%d").date()
                if month_start.day != 1:
                    self.stderr.write(
                        self.style.ERROR(
                            f"--month must be the first day of a month, got: {raw}"
                        )
                    )
                    return
            except ValueError:
                self.stderr.write(
                    self.style.ERROR(
                        f"Invalid date format for --month: '{raw}'. Use YYYY-MM-DD."
                    )
                )
                return
        else:
            month_start = date.today().replace(day=1)

        self.stdout.write(f"Generating tray schedule for {month_start:%B %Y} …")

        generate_tray_monthly_schedule(month_start)

        self.stdout.write(
            self.style.SUCCESS(
                f"Tray monthly schedule generated successfully for {month_start:%B %Y}"
            )
        )
