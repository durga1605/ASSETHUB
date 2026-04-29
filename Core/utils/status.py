"""Utility functions for determining the status of instruments generating QR codes."""

from io import BytesIO
import base64
from datetime import timedelta
import qrcode
from dateutil.relativedelta import relativedelta
from ..models.instruments import CalibrationRecord


def generate_qr_code_base64(data: str) -> str:
    """Generate a QR code for the given data and return it as a base64-encoded PNG string."""
    qr = qrcode.make(data)
    buffer = BytesIO()
    qr.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode()


def get_instrument_status(inst, today):
    """Determines the calibration status of an instrument planned calibration date."""
    due_soon_limit = today + timedelta(days=10)

    last_record = (
        CalibrationRecord.objects.filter(instrument=inst)
        .order_by("-date", "-id")
        .first()
    )

    if last_record and last_record.status in ["FAIL", "STO"]:
        return "BLOCKED", None

    last_calibration_date = inst.calibration_date

    if inst.calibration_unit == "days":
        planned = last_calibration_date + timedelta(days=inst.calibration_frequency)
    elif inst.calibration_unit == "months":
        planned = last_calibration_date + relativedelta(
            months=inst.calibration_frequency
        )
    elif inst.calibration_unit == "years":
        planned = last_calibration_date + relativedelta(
            years=inst.calibration_frequency
        )
    else:
        return "NO PLAN", None

    if planned < today:
        return "OVERDUE", planned
    if today <= planned <= due_soon_limit:
        return "DUE SOON", planned

    return "SCHEDULED", planned
