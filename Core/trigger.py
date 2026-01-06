from django.utils import timezone
from datetime import timedelta
from .models import FMEAPart, FMEAHistory
from .tasks import (
    send_completed_reviews_mail,
    send_pending_reviews_mail,
    send_upcoming_reviews_mail,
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
        # "fpdped2@lgb.co.in",
    ]
    cc_recipients = [
        # "n.lakshmanan@lgb.co.in",
        # "k.kumar@lgb.co.in",
        # "pgr.itd@lgb.co.in",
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
        # "fpdped2@lgb.co.in",
    ]
    cc_recipients = [
        # "n.lakshmanan@lgb.co.in",
        # "k.kumar@lgb.co.in",
        # "pgr.itd@lgb.co.in",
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
