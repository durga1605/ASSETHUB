from django.core.mail import EmailMessage
from django.template.loader import render_to_string


def send_completed_reviews_mail(to_emails, cc_emails, bcc_emails, context):
    html = render_to_string("emails/completed_review_emails.html", context)
    email = EmailMessage(
        "Completed FMEA Reviews", html, to=to_emails, cc=cc_emails, bcc=bcc_emails
    )
    email.content_subtype = "html"
    email.send()


def send_pending_reviews_mail(to_emails, cc_emails, bcc_emails, context):
    html = render_to_string("emails/pending_emails.html", context)
    email = EmailMessage(
        "Pending FMEA Ticket Reviews", html, to=to_emails, cc=cc_emails, bcc=bcc_emails
    )
    email.content_subtype = "html"
    email.send()


def send_upcoming_reviews_mail(to_emails, cc_emails, bcc_emails, context):
    html = render_to_string("emails/upcoming_emails.html", context)
    email = EmailMessage(
        "Upcoming FMEA Ticket Reviews", html, to=to_emails, cc=cc_emails, bcc=bcc_emails
    )
    email.content_subtype = "html"
    email.send()
