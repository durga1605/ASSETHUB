from datetime import timedelta

from dateutil.relativedelta import relativedelta
from django.core.management.base import BaseCommand
from django.template.loader import render_to_string
from django.utils import timezone

from Core.models import (
    CalibrationRecord,
    FMEAHistory,
    FMEAPart,
    Instrument,
    MenuMaster,
    PlantMailConfig,
)


class Command(BaseCommand):
    help = "Print email contents for testing"

    def handle(self, *args, **kwargs):
        today = timezone.now().date()
        due_soon_limit = today + timedelta(days=10)

        fmea_menu = MenuMaster.objects.get(code="PFMEA")
        calib_menu = MenuMaster.objects.get(code="CALIBRATION")

        configs = PlantMailConfig.objects.filter(
            is_active=True, menu=fmea_menu
        ).select_related("plant")

        for config in configs:
            plant = config.plant
            self.stdout.write(self.style.SUCCESS(f"\n=== {plant.name} ==="))

            # Pending FMEA
            parts = FMEAPart.objects.filter(plant=plant, next_review_date__isnull=False)
            pending_qs = parts.filter(next_review_date__lt=today)
            pending = []
            for p in pending_qs:
                p.days_until = (p.next_review_date - today).days
                p.status = "Overdue"
                pending.append(p)
            pending.sort(key=lambda i: i.days_until)

            self.stdout.write(
                self.style.SUCCESS(f"\n--- Pending FMEA ({len(pending)} records) ---")
            )
            html = render_to_string(
                "emails/pending_emails.html", {"pending": pending, "plant": plant}
            )

            # Upcoming FMEA
            upcoming_qs = parts.filter(
                next_review_date__gte=today,
                next_review_date__lte=today + timedelta(days=7),
            )
            upcoming = []
            for u in upcoming_qs:
                u.days_until = (u.next_review_date - today).days
                if u.days_until == 0:
                    u.status = "Due Today"
                elif u.days_until == 1:
                    u.status = "Due Tomorrow"
                else:
                    u.status = f"Due in {u.days_until} days"
                upcoming.append(u)
            upcoming.sort(key=lambda i: i.days_until)

            self.stdout.write(
                self.style.SUCCESS(f"\n--- Upcoming FMEA ({len(upcoming)} records) ---")
            )
            html = render_to_string(
                "emails/upcoming_emails.html", {"upcoming": upcoming, "plant": plant}
            )

            # Completed FMEA
            last_monday = today - timedelta(days=today.weekday() + 7)
            last_saturday = last_monday + timedelta(days=5)
            completed = FMEAHistory.objects.filter(
                completed=True,
                part__plant=plant,
                review_date__range=(last_monday, last_saturday),
            )

            self.stdout.write(
                self.style.SUCCESS(
                    f"\n--- Completed FMEA ({len(completed)} records) ---"
                )
            )
            html = render_to_string(
                "emails/completed_review_emails.html",
                {
                    "completed": completed,
                    "start": last_monday,
                    "end": last_saturday,
                    "start_str": last_monday.strftime("%d %b %Y"),
                    "end_str": last_saturday.strftime("%d %b %Y"),
                    "plant": plant,
                },
            )

        # Calibration mails
        calib_configs = PlantMailConfig.objects.filter(
            is_active=True, menu=calib_menu
        ).select_related("plant")

        for config in calib_configs:
            plant = config.plant
            self.stdout.write(
                self.style.SUCCESS(f"\n=== Calibration: {plant.name} ===")
            )

            overdue = []
            due_soon = []

            instruments = Instrument.objects.filter(plant=plant)
            for inst in instruments:
                last_record = (
                    CalibrationRecord.objects.filter(instrument=inst)
                    .order_by("-date", "-id")
                    .first()
                )
                if last_record and getattr(last_record, "location", None):
                    inst.calibration_location = last_record.location
                else:
                    inst.calibration_location = inst.issued_location

                if not inst.calibration_date:
                    continue

                if inst.calibration_unit == "days":
                    planned = inst.calibration_date + timedelta(
                        days=inst.calibration_frequency
                    )
                elif inst.calibration_unit == "months":
                    planned = inst.calibration_date + relativedelta(
                        months=inst.calibration_frequency
                    )
                elif inst.calibration_unit == "years":
                    planned = inst.calibration_date + relativedelta(
                        years=inst.calibration_frequency
                    )
                else:
                    continue

                days_until = (planned - today).days
                inst.planned_date = planned
                inst.days_until = days_until

                if planned < today:
                    inst.status = "Overdue"
                    overdue.append(inst)
                elif today <= planned <= due_soon_limit:
                    inst.status = "Due Soon"
                    due_soon.append(inst)

            overdue = sorted(overdue, key=lambda i: i.days_until)
            due_soon = sorted(due_soon, key=lambda i: i.days_until)

            self.stdout.write(
                self.style.SUCCESS(
                    f"\n--- Overdue Instruments ({len(overdue)} records) ---"
                )
            )
            er = len(overdue)
            print(f"Overdue count: {er}")  # Debug print
            html = render_to_string(
                "emails/instcalib_overdue.html", {"overdue": er, "plant": plant}
            )

            self.stdout.write(
                self.style.SUCCESS(
                    f"\n--- Due Soon Instruments ({len(due_soon)} records) ---"
                )
            )
            er = len(due_soon)
            print(f"Due soon count: {er}")  # Debug print
            html = render_to_string(
                "emails/instcalib_duesoon.html",
                {"due_soon": due_soon, "count": overdue, "plant": plant},
            )

            # Completed Calibration
            last_monday = today - timedelta(days=today.weekday() + 7)
            last_sunday = last_monday + timedelta(days=6)
            completed = CalibrationRecord.objects.filter(
                status="PASS",
                instrument__plant=plant,
                date__range=(last_monday, last_sunday),
            ).select_related("instrument")

            self.stdout.write(
                self.style.SUCCESS(
                    f"\n--- Completed Calibrations ({len(completed)} records) ---"
                )
            )
            html = render_to_string(
                "emails/instcalib_completed.html",
                {
                    "completed": completed,
                    "start": last_monday,
                    "end": last_sunday,
                    "start_str": last_monday.strftime("%d %b %Y"),
                    "end_str": last_sunday.strftime("%d %b %Y"),
                    "plant": plant,
                },
            )

        self.stdout.write(self.style.SUCCESS("\nDone!"))
