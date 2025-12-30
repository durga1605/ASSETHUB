from django.utils import timezone
from .models import FMEAPart, FMEAHistory
from .tasks import (
    send_completed_reviews_mail,
    send_pending_reviews_mail,
    send_upcoming_reviews_mail,
)


def send_daily_fmea_mails():
    today = timezone.now().date()

    completed = FMEAHistory.objects.filter(completed=True)
    pending = FMEAPart.objects.filter(next_review_date__lt=today)
    upcoming = FMEAPart.objects.filter(
        next_review_date__gte=today,
        next_review_date__lte=today + timezone.timedelta(days=7),
    )

    recipients = ["n.durgadevi@lgb.co.in"]

    send_completed_reviews_mail(recipients, {"completed": completed})
    send_pending_reviews_mail(recipients, {"pending": pending})
    send_upcoming_reviews_mail(recipients, {"upcoming": upcoming})
