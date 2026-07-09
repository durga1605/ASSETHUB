"""Utility functions for generating the monthly tray calibration schedule."""

from django.db.models import Count

from Core.models.tray_calibration import (
    TrayCalibration,
    TrayMonthCount,
    TrayMonthPlan,
)


def _planned_date_for_month(tray, month_start):
    """
    Return the tray's next_cleaning_date if it falls in month_start's month,
    otherwise None.
    """
    nd = tray.next_cleaning_date
    if nd and nd.year == month_start.year and nd.month == month_start.month:
        return nd
    return None


def save_tray_monthly_counts(month_start):
    """
    Create or update TrayMonthCount rows from TrayMonthPlan entries
    for the given month.

    Two rows per plant/division combination:
      1. plant + division  (division-level count)
      2. plant + None      (plant-wide count, only when no division filter)
    """
    plans = TrayMonthPlan.objects.filter(month=month_start)

    # ── division-level counts ─────────────────────────────────────────────
    div_counts = plans.values("tray__plant", "tray__division").annotate(
        total=Count("id")
    )
    for row in div_counts:
        plant_id = row["tray__plant"]
        division_id = row["tray__division"]
        if division_id is None:
            continue  # handled in plant-level block below
        item, created = TrayMonthCount.objects.get_or_create(
            month=month_start,
            plant_id=plant_id,
            division_id=division_id,
            defaults={"scheduled_count": row["total"]},
        )
        if not created and row["total"] > item.scheduled_count:
            item.scheduled_count = row["total"]
            item.save(update_fields=["scheduled_count", "updated_at"])

    # ── plant-level counts (division=None) ────────────────────────────────
    plant_counts = plans.values("tray__plant").annotate(total=Count("id"))
    for row in plant_counts:
        plant_id = row["tray__plant"]
        item, created = TrayMonthCount.objects.get_or_create(
            month=month_start,
            plant_id=plant_id,
            division=None,
            defaults={"scheduled_count": row["total"]},
        )
        if not created and row["total"] > item.scheduled_count:
            item.scheduled_count = row["total"]
            item.save(update_fields=["scheduled_count", "updated_at"])


def generate_tray_monthly_schedule(month_start):
    """
    Walk every TrayCalibration and, if its next_cleaning_date falls within
    month_start's month, create a TrayMonthPlan entry (idempotent).
    Then persist the scheduled counts.
    """
    trays = TrayCalibration.objects.select_related(
        "plant", "division", "tray_type", "tray_issued_location"
    ).all()

    for tray in trays:
        planned = _planned_date_for_month(tray, month_start)
        if not planned:
            continue
        TrayMonthPlan.objects.get_or_create(
            tray=tray,
            month=month_start,
            defaults={"planned_date": planned},
        )

    save_tray_monthly_counts(month_start)
