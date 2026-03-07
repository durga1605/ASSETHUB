from datetime import timedelta
from dateutil.relativedelta import relativedelta
from Core.models import CalibrationRecord
from io import BytesIO
import base64
import qrcode


def generate_qr_code_base64(data: str) -> str:
    """Generate a QR code for the given data and return it as a base64-encoded PNG string."""
    qr = qrcode.make(data)
    buffer = BytesIO()
    qr.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode()


def get_instrument_status(inst, today):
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
    elif today <= planned <= due_soon_limit:
        return "DUE SOON", planned
    else:
        return "SCHEDULED", planned
