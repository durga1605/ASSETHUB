from django.utils import timezone
from datetime import timedelta
from .models import FMEAPart, FMEAHistory, Instrument, CalibrationRecord
from dateutil.relativedelta import relativedelta
from .tasks import (
    send_completed_reviews_mail,
    send_pending_reviews_mail,
    send_upcoming_reviews_mail,
    send_overdue_instruments_mail,
    send_due_soon_instruments_mail,
    send_completed_calibrations_mail,
)


def send_daily_fmea_mails():
    today = timezone.now().date()

    pending = FMEAPart.objects.filter(next_review_date__lt=today)

    upcoming = FMEAPart.objects.filter(
        next_review_date__gte=today,
        next_review_date__lte=today + timezone.timedelta(days=7),
    )

    # 🔹 ADD THIS BLOCK
    for p in pending:
        p.days_until = (p.next_review_date - today).days
        p.status = "Overdue" if p.days_until < 0 else "Due"

    for u in upcoming:
        u.days_until = (u.next_review_date - today).days

        if u.days_until == 0:
            u.status = "Due Today"
        elif u.days_until == 1:
            u.status = "Due Tomorrow"
        else:
            u.status = f"Due in {u.days_until} days"

    to_recipients = [
        "fpdped2@lgb.co.in",
    ]
    cc_recipients = [
        "n.lakshmanan@lgb.co.in",
        "k.kumar@lgb.co.in",
        "pgr.itd@lgb.co.in",
    ]
    bcc_recipients = [
        "n.durgadevi@lgb.co.in",
    ]
    send_pending_reviews_mail(
        to_recipients, cc_recipients, bcc_recipients, {"pending": pending}
    )
    send_upcoming_reviews_mail(
        to_recipients, cc_recipients, bcc_recipients, {"upcoming": upcoming}
    )


def send_weekly_completed_fmea_mails():
    today = timezone.now().date()

    # Previous week: Monday → Saturday
    last_monday = today - timedelta(days=today.weekday() + 7)
    last_saturday = last_monday + timedelta(days=5)
    completed = FMEAHistory.objects.filter(
        completed=True,
        review_date__range=(last_monday, last_saturday),
    )

    if not completed.exists():
        return

    to_recipients = [
        "fpdped2@lgb.co.in",
    ]
    cc_recipients = [
        "n.lakshmanan@lgb.co.in",
        "k.kumar@lgb.co.in",
        "pgr.itd@lgb.co.in",
    ]
    bcc_recipients = [
        "n.durgadevi@lgb.co.in",
    ]

    context = {
        "completed": completed,
        "start": last_monday,
        "end": last_saturday,
        "start_str": last_monday.strftime("%d %b %Y"),
        "end_str": last_saturday.strftime("%d %b %Y"),
    }

    send_completed_reviews_mail(to_recipients, cc_recipients, bcc_recipients, context)


def send_daily_calibration_mails():
    today = timezone.now().date()
    due_soon_limit = today + timedelta(days=10)

    overdue = []
    due_soon = []

    instruments = Instrument.objects.all()

    for inst in instruments:

        last_record = (
            CalibrationRecord.objects.filter(instrument=inst)
            .order_by("-date", "-id")
            .first()
        )

        # Skip FAIL/STO
        if last_record and last_record.status in ["FAIL", "STO"]:
            continue

        last_calibration_date = inst.calibration_date
        if not last_calibration_date:
            continue

        # Planned date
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

    # Recipients (same pattern as FMEA)
    to_recipients = [
        "s.rangaraj@lgb.co.in",
        "fpd@lgb.co.in",
        "p.siva@lgb.co.in",
        "v.johnpaul@lgb.co.in",
    ]
    cc_recipients = [
        "pgr.itd@lgb.co.in",
    ]
    bcc_recipients = ["n.durgadevi@lgb.co.in"]

    if overdue:
        send_overdue_instruments_mail(
            to_recipients,
            cc_recipients,
            bcc_recipients,
            {
                "overdue": overdue,
                "count": len(overdue),
            },
        )

    if due_soon:
        send_due_soon_instruments_mail(
            to_recipients,
            cc_recipients,
            bcc_recipients,
            {
                "due_soon": due_soon,
                "count": len(due_soon),
            },
        )


def send_weekly_completed_calibration_mails():
    today = timezone.now().date()

    # Previous week Monday → Sunday
    last_monday = today - timedelta(days=today.weekday() + 7)
    last_sunday = last_monday + timedelta(days=6)

    completed = CalibrationRecord.objects.filter(
        status="PASS",
        date__range=(last_monday, last_sunday),
    ).select_related("instrument")

    if not completed.exists():
        return

    to_recipients = ["n.naveenkumar@lgb.co.in"]
    cc_recipients = []
    bcc_recipients = ["n.durgadevi@lgb.co.in"]

    context = {
        "completed": completed,
        "count": completed.count(),
        "start": last_monday,
        "end": last_sunday,
        "start_str": last_monday.strftime("%d %b %Y"),
        "end_str": last_sunday.strftime("%d %b %Y"),
    }

    send_completed_calibrations_mail(
        to_recipients,
        cc_recipients,
        bcc_recipients,
        context,
    )
