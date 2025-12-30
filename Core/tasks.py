from django.core.mail import EmailMessage
from django.template.loader import render_to_string


def send_simple_mail():
    email = EmailMessage(
        subject="Test Mail",
        body="This is a test mail from Django.",
        to=["n.durgadevi@lgb.co.in"],
    )
    email.send()


def send_html_mail(user_email, name):
    html_content = render_to_string("email/notification.html", {"name": name})

    email = EmailMessage(
        subject="Notification",
        body=html_content,
        to=[user_email],
    )
    email.content_subtype = "html"
    email.send()


def send_completed_reviews_mail(to_emails, context):
    html = render_to_string("emails/completed_review_emails.html", context)
    email = EmailMessage("Completed FMEA Reviews", html, to=to_emails)
    email.content_subtype = "html"
    email.send()


def send_pending_reviews_mail(to_emails, context):
    html = render_to_string("emails/pending_emails.html", context)
    email = EmailMessage("Pending FMEA Ticket Reviews", html, to=to_emails)
    email.content_subtype = "html"
    email.send()


def send_upcoming_reviews_mail(to_emails, context):
    html = render_to_string("emails/upcoming_emails.html", context)
    email = EmailMessage("Upcoming FMEA Ticket Reviews", html, to=to_emails)
    email.content_subtype = "html"
    email.send()
