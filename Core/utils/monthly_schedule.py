from ..models.instruments import Instrument, CalibrationMonthPlan
from Core.utils.status import get_instrument_status


def generate_monthly_schedule(month_start):

    instruments = Instrument.objects.all()

    for inst in instruments:

        status, planned = get_instrument_status(inst, month_start)

        if not planned:
            continue

        if planned.year == month_start.year and planned.month == month_start.month:

            CalibrationMonthPlan.objects.get_or_create(
                instrument=inst, month=month_start, defaults={"planned_date": planned}
            )
