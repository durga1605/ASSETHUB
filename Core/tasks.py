from django.core.mail import EmailMessage
from django.template.loader import render_to_string
from django.conf import settings


def send_completed_reviews_mail(to_emails, cc_emails, bcc_emails, context):
    html = render_to_string("emails/completed_review_emails.html", context)
    email = EmailMessage(
        subject="Completed FMEA Reviews",
        body=html,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=to_emails,
        cc=cc_emails,
        bcc=bcc_emails,
    )
    email.content_subtype = "html"
    email.send()


def send_pending_reviews_mail(to_emails, cc_emails, bcc_emails, context):
    html = render_to_string("emails/pending_emails.html", context)

    email = EmailMessage(
        subject="Pending FMEA Ticket Reviews",
        body=html,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=to_emails,
        cc=cc_emails,
        bcc=bcc_emails,
    )

    email.content_subtype = "html"
    email.send()


def send_upcoming_reviews_mail(to_emails, cc_emails, bcc_emails, context):
    html = render_to_string("emails/upcoming_emails.html", context)
    email = EmailMessage(
        subject="Upcoming FMEA Ticket Reviews",
        body=html,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=to_emails,
        cc=cc_emails,
        bcc=bcc_emails,
    )
    email.content_subtype = "html"
    email.send()
