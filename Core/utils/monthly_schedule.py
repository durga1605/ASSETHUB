"""Utility functions for generating the monthly calibration schedule based on planned dates."""

from django.db.models import Count
from Core.utils.status import get_instrument_status
from ..models.instruments import (
    Instrument,
    CalibrationMonthPlan,
    CalibrationMonthCount,
)


def save_monthly_scheduled_counts(month_start):
    """Create or update saved scheduled counts for the month."""
    plans = CalibrationMonthPlan.objects.filter(month=month_start)

    month_counts = plans.values("instrument__plant", "instrument__division").annotate(
        total=Count("id")
    )

    for row in month_counts:
        plant_id = row["instrument__plant"]
        division_id = row["instrument__division"]
        item, created = CalibrationMonthCount.objects.get_or_create(
            month=month_start,
            plant_id=plant_id,
            division_id=division_id,
            defaults={"scheduled_count": row["total"]},
        )
        if not created and row["total"] > item.scheduled_count:
            item.scheduled_count = row["total"]
            item.save()

    plant_counts = plans.values("instrument__plant").annotate(total=Count("id"))

    for row in plant_counts:
        plant_id = row["instrument__plant"]
        item, created = CalibrationMonthCount.objects.get_or_create(
            month=month_start,
            plant_id=plant_id,
            division=None,
            defaults={"scheduled_count": row["total"]},
        )
        if not created and row["total"] > item.scheduled_count:
            item.scheduled_count = row["total"]
            item.save()


def generate_monthly_schedule(month_start):
    """Generate the monthly schedule for calibration based on planned dates."""

    instruments = Instrument.objects.all()

    for inst in instruments:
        _, planned = get_instrument_status(inst, month_start)
        if not planned:
            continue
        if planned.year == month_start.year and planned.month == month_start.month:
            CalibrationMonthPlan.objects.get_or_create(
                instrument=inst,
                month=month_start,
                defaults={"planned_date": planned},
            )

    save_monthly_scheduled_counts(month_start)
