"""This module defines scheduled tasks that run daily or  email notifications about pending"""

from datetime import timedelta
from dateutil.relativedelta import relativedelta
from django.utils import timezone
from Accounts.models import Plant, Division
from Core.models.extra import PlantMailConfig, MenuMaster
from Core.models.instruments import Instrument, CalibrationRecord
from Core.models.fmea import (
    FMEAPart,
    FMEAHistory,
)


from .tasks import (
    send_completed_reviews_mail,
    send_pending_reviews_mail,
    send_upcoming_reviews_mail,
    send_overdue_instruments_mail,
    send_due_soon_instruments_mail,
    send_completed_calibrations_mail,
    send_metallurgy_report_pending_approval_mail,
    send_metallurgy_report_approved_mail,
)

DIVISION_WISE_PLANT_CODE = "123"


def get_menu_mail_recipients(plant, menu_code, division=None):
    """Resolve mail recipients by menu/plant with division support for plant 123."""
    if not plant:
        return {"to": [], "cc": [], "bcc": []}

    if isinstance(plant, str):
        plant = Plant.objects.filter(code=plant).first()
    if not plant:
        return {"to": [], "cc": [], "bcc": []}

    menu = MenuMaster.objects.filter(code=menu_code).first()
    if not menu:
        menu = MenuMaster.objects.filter(name__iexact=menu_code).first()
    if not menu:
        return {"to": [], "cc": [], "bcc": []}

    config = PlantMailConfig.objects.filter(
        plant=plant, menu=menu, division__isnull=True, is_active=True
    ).first()
    if not config:
        return {"to": [], "cc": [], "bcc": []}

    if plant.code == DIVISION_WISE_PLANT_CODE:
        division_code = None
        if isinstance(division, Division):
            division_code = division.code
        elif division:
            division_code = str(division)

        if division_code:
            to_list = config.get_division_to_list(division_code)
            cc_list = config.get_division_cc_list(division_code)
            bcc_list = config.get_division_bcc_list(division_code)
            if not to_list:
                to_list = config.get_to_list()
                cc_list = config.get_cc_list()
                bcc_list = config.get_bcc_list()
            return {"to": to_list, "cc": cc_list, "bcc": bcc_list}

    return {
        "to": config.get_to_list(),
        "cc": config.get_cc_list(),
        "bcc": config.get_bcc_list(),
    }


def notify_metallurgy_report_pending(ticket, report, submitted_by):
    """Mail division (via PlantMailConfig + METALLURGY) when report submitted, pending approval."""
    if not ticket or not getattr(ticket, "plant", None):
        return
    division = ticket.division or (
        getattr(report, "division", None) if report is not None else None
    )
    try:
        recipients = get_menu_mail_recipients(
            plant=ticket.plant,
            menu_code="METALLURGY",
            division=division,
        )
        send_metallurgy_report_pending_approval_mail(
            recipients["to"],
            recipients["cc"],
            recipients["bcc"],
            {
                "ticket": ticket,
                "report": report,
                "plant": ticket.plant,
                "division": division,
                "submitted_by": submitted_by or "-",
            },
        )
    except Exception as exc:
        print("notify_metallurgy_report_pending:", str(exc))


def notify_metallurgy_report_approved(ticket, report, approved_by):
    """One approved-mail per TO address for division-scoped METALLURGY recipients."""
    if not ticket or not getattr(ticket, "plant", None):
        return
    division = ticket.division or (
        getattr(report, "division", None) if report is not None else None
    )
    try:
        recipients = get_menu_mail_recipients(
            plant=ticket.plant,
            menu_code="METALLURGY",
            division=division,
        )
        send_metallurgy_report_approved_mail(
            recipients["to"],
            recipients["cc"],
            recipients["bcc"],
            {
                "ticket": ticket,
                "report": report,
                "plant": ticket.plant,
                "division": division,
                "approved_by": approved_by or "-",
            },
        )
    except Exception as exc:
        print("notify_metallurgy_report_approved:", str(exc))


def send_daily_fmea_mails():
    """Sends daily email notifications about pending and upcoming FMEA reviews for each plant."""
    today = timezone.now().date()

    fmea_menu = MenuMaster.objects.get(code="PFMEA")

    configs = PlantMailConfig.objects.filter(
        is_active=True, menu=fmea_menu, division__isnull=True
    ).select_related("plant")

    for config in configs:
        plant = config.plant

        parts = FMEAPart.objects.filter(plant=plant, next_review_date__isnull=False)

        pending_qs = parts.filter(next_review_date__lt=today)

        upcoming_qs = parts.filter(
            next_review_date__gte=today,
            next_review_date__lte=today + timedelta(days=7),
        )

        pending = []
        upcoming = []

        # 🔴 Pending
        for p in pending_qs:
            p.days_until = (p.next_review_date - today).days
            p.status = "Overdue"
            pending.append(p)

        # 🟡 Upcoming
        for u in upcoming_qs:
            u.days_until = (u.next_review_date - today).days
            if u.days_until == 0:
                u.status = "Due Today"
            elif u.days_until == 1:
                u.status = "Due Tomorrow"
            else:
                u.status = f"Due in {u.days_until} days"
            upcoming.append(u)

        # sort by urgency
        pending.sort(key=lambda i: i.days_until)
        upcoming.sort(key=lambda i: i.days_until)

        # send mails only if data
        send_pending_reviews_mail(
            config.get_to_list(),
            config.get_cc_list(),
            config.get_bcc_list(),
            {"pending": pending, "plant": plant},
        )
        send_upcoming_reviews_mail(
            config.get_to_list(),
            config.get_cc_list(),
            config.get_bcc_list(),
            {"upcoming": upcoming, "plant": plant},
        )


def send_weekly_completed_fmea_mails():
    """Sends weekly email notifications about completed FMEA reviews for each plant."""
    today = timezone.now().date()

    last_monday = today - timedelta(days=today.weekday() + 7)
    last_saturday = last_monday + timedelta(days=5)

    fmea_menu = MenuMaster.objects.get(code="PFMEA")

    configs = PlantMailConfig.objects.filter(
        is_active=True, menu=fmea_menu, division__isnull=True
    ).select_related("plant")

    for config in configs:
        plant = config.plant

        completed = FMEAHistory.objects.filter(
            completed=True,
            part__plant=plant,
            review_date__range=(last_monday, last_saturday),
        )

        if not completed.exists():
            continue

        context = {
            "completed": completed,
            "start": last_monday,
            "end": last_saturday,
            "start_str": last_monday.strftime("%d %b %Y"),
            "end_str": last_saturday.strftime("%d %b %Y"),
            "plant": plant,
        }

        send_completed_reviews_mail(
            config.get_to_list(), config.get_cc_list(), config.get_bcc_list(), context
        )


def send_daily_calibration_mails():
    """Sends daily email notifications about  calibrations for each plant."""
    today = timezone.now().date()
    due_soon_limit = today + timedelta(days=10)

    calib_menu = MenuMaster.objects.get(code="CALIBRATION")

    configs = PlantMailConfig.objects.filter(
        is_active=True, menu=calib_menu, division__isnull=True
    ).select_related("plant")

    for config in configs:
        plant = config.plant

        overdue = []
        due_soon = []

        instruments = Instrument.objects.filter(plant=plant)

        for inst in instruments:

            last_record = (
                CalibrationRecord.objects.filter(instrument=inst)
                .order_by("-date", "-id")
                .first()
            )

            # Skip FAIL / STO / SERVICE instruments
            if last_record and last_record.status in ["FAIL", "STO", "SERVICE"]:
                continue

            # attach location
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

        send_overdue_instruments_mail(
            config.get_to_list(),
            config.get_cc_list(),
            config.get_bcc_list(),
            {"overdue": overdue, "count": len(overdue), "plant": plant},
        )
        send_due_soon_instruments_mail(
            config.get_to_list(),
            config.get_cc_list(),
            config.get_bcc_list(),
            {"due_soon": due_soon, "count": len(due_soon), "plant": plant},
        )


def send_weekly_completed_calibration_mails():
    """Sends weekly email notifications about completed instrument calibrations for each plant."""
    today = timezone.now().date()

    last_monday = today - timedelta(days=today.weekday() + 7)
    last_sunday = last_monday + timedelta(days=6)

    calib_menu = MenuMaster.objects.get(code="CALIBRATION")

    configs = PlantMailConfig.objects.filter(
        is_active=True, menu=calib_menu, division__isnull=True
    ).select_related("plant")

    for config in configs:
        plant = config.plant

        completed = CalibrationRecord.objects.filter(
            status="PASS",
            instrument__plant=plant,
            date__range=(last_monday, last_sunday),
        ).select_related("instrument")

        if not completed.exists():
            continue

        context = {
            "completed": completed,
            "count": completed.count(),
            "start": last_monday,
            "end": last_sunday,
            "start_str": last_monday.strftime("%d %b %Y"),
            "end_str": last_sunday.strftime("%d %b %Y"),
            "plant": plant,
        }

        send_completed_calibrations_mail(
            config.get_to_list(),
            config.get_cc_list(),
            config.get_bcc_list(),
            context,
        )
