import requests
from django.core.mail import EmailMessage, EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings


def send_completed_reviews_mail(to_emails, cc_emails, bcc_emails, context):
    html = render_to_string("emails/completed_review_emails.html", context)

    payload = {
        "to": to_emails,
        "cc": cc_emails,
        "bcc": bcc_emails,
        "subject": "Completed FMEA Reviews",
        "body": html,
        "display_name": "Asset Hub",
    }

    headers = {
        "Authorization": f"Secret {settings.MAIL_TOKEN}",
        "Content-Type": "application/json",
    }

    try:
        res = requests.post(
            settings.MAIL_API_URL, headers=headers, json=payload, timeout=10
        )
        print("Completed mail:", res.status_code, res.text)
    except Exception as e:
        print("Completed mail error:", str(e))


def send_pending_reviews_mail(to_emails, cc_emails, bcc_emails, context):
    html = render_to_string("emails/pending_emails.html", context)
    to_emails = [e for e in to_emails if e]
    cc_emails = [e for e in (cc_emails or []) if e]
    bcc_emails = [e for e in (bcc_emails or []) if e]

    if not to_emails:
        return
    payload = {
        "to": to_emails,
        "cc": cc_emails,
        "bcc": bcc_emails,
        "subject": "Pending FMEA Ticket Reviews",
        "body": html,
        "display_name": "Asset Hub",
    }

    headers = {
        "Authorization": f"Secret {settings.MAIL_TOKEN}",
        "Content-Type": "application/json",
    }

    res = requests.post(settings.MAIL_API_URL, headers=headers, json=payload)
    print("Pending mail:", res.status_code, res.text)
    print("Pending HTML size:", len(html))


def send_upcoming_reviews_mail(to_emails, cc_emails, bcc_emails, context):
    html = render_to_string("emails/upcoming_emails.html", context)
    to_emails = [e for e in to_emails if e]
    cc_emails = [e for e in (cc_emails or []) if e]
    bcc_emails = [e for e in (bcc_emails or []) if e]

    if not to_emails:
        return
    payload = {
        "to": to_emails,
        "cc": cc_emails,
        "bcc": bcc_emails,
        "subject": "Upcoming FMEA Ticket Reviews",
        "body": html,
        "display_name": "Asset Hub",
    }

    headers = {
        "Authorization": f"Secret {settings.MAIL_TOKEN}",
        "Content-Type": "application/json",
    }

    res = requests.post(settings.MAIL_API_URL, headers=headers, json=payload)
    print("Upcoming mail:", res.status_code, res.text)
    print("Upcoming HTML size:", len(html))


def send_overdue_instruments_mail(to, cc, bcc, context):
    subject = "Overdue Calibrations Non Standard Instruments"

    html_body = render_to_string("emails/instcalib_overdue.html", context)

    payload = {
        "to": to,
        "cc": cc,
        "bcc": bcc,
        "subject": subject,
        "body": html_body,
        "display_name": "Asset Hub",
    }

    headers = {
        "Authorization": f"Secret {settings.MAIL_TOKEN}",
        "Content-Type": "application/json",
    }

    try:
        res = requests.post(
            settings.MAIL_API_URL, headers=headers, json=payload, timeout=10
        )
        print("Overdue instruments mail:", res.status_code, res.text, context["plant"])
    except Exception as e:
        print("Overdue instruments mail error:", str(e), context["plant"])


def send_due_soon_instruments_mail(to, cc, bcc, context):
    subject = "Calibration Due Soon Non standard Instruments"

    html_body = render_to_string("emails/instcalib_duesoon.html", context)

    payload = {
        "to": to,
        "cc": cc,
        "bcc": bcc,
        "subject": subject,
        "body": html_body,
        "display_name": "Asset Hub",
    }

    headers = {
        "Authorization": f"Secret {settings.MAIL_TOKEN}",
        "Content-Type": "application/json",
    }

    try:
        res = requests.post(
            settings.MAIL_API_URL, headers=headers, json=payload, timeout=10
        )
        print("Due soon instruments mail:", res.status_code, res.text, context["plant"])
    except Exception as e:
        print("Due soon instruments mail error:", str(e), context["plant"])


def send_completed_calibrations_mail(to, cc, bcc, context):
    subject = "Weekly Completed Non standard Instrument Calibrations"

    html_body = render_to_string("emails/instcalib_completed.html", context)

    payload = {
        "to": to,
        "cc": cc,
        "bcc": bcc,
        "subject": subject,
        "body": html_body,
        "display_name": "Asset Hub",
    }

    headers = {
        "Authorization": f"Secret {settings.MAIL_TOKEN}",
        "Content-Type": "application/json",
    }

    try:
        res = requests.post(
            settings.MAIL_API_URL, headers=headers, json=payload, timeout=10
        )
        print("Completed calibrations mail:", res.status_code, res.text)
    except Exception as e:
        print("Completed calibrations mail error:", str(e))
