"""This module defines scheduled tasks that run daily or weekly to send email notifications"""

import requests
from django.template.loader import render_to_string
from django.conf import settings


def _send_mail_one_by_one(to_emails, cc_emails, bcc_emails, subject, html, log_label):
    """Send one mail per TO recipient (keeps loop behavior consistent)."""
    to_emails = [e for e in (to_emails or []) if e]
    cc_emails = [e for e in (cc_emails or []) if e]
    bcc_emails = [e for e in (bcc_emails or []) if e]
    if not to_emails:
        return

    headers = {
        "Authorization": f"Secret {settings.MAIL_TOKEN}",
        "Content-Type": "application/json",
    }
    for addr in to_emails:
        payload = {
            "to": [addr],
            "cc": cc_emails,
            "bcc": bcc_emails,
            "subject": subject,
            "body": html,
            "display_name": "Asset Hub",
        }
        try:
            res = requests.post(
                settings.MAIL_API_URL, headers=headers, json=payload, timeout=10
            )
            print(f"{log_label}:", addr, res.status_code, res.text)
        except Exception as e:
            print(f"{log_label} error:", addr, str(e))


def send_completed_reviews_mail(to_emails, cc_emails, bcc_emails, context):
    """Sends an email notification about completed FMEA reviews."""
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
    """Sends an email notification about pending FMEA reviews."""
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

    res = requests.post(
        settings.MAIL_API_URL, headers=headers, json=payload, timeout=10
    )
    print("Pending mail:", res.status_code, res.text)
    print("Pending HTML size:", len(html))


def send_upcoming_reviews_mail(to_emails, cc_emails, bcc_emails, context):
    """Sends an email notification about upcoming FMEA reviews."""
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

    res = requests.post(
        settings.MAIL_API_URL, headers=headers, json=payload, timeout=10
    )
    print("Upcoming mail:", res.status_code, res.text)
    print("Upcoming HTML size:", len(html))


def send_overdue_instruments_mail(to, cc, bcc, context):
    """Sends an email notification about overdue instrument calibrations."""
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
    """Sends an email notification about upcoming instrument calibrations."""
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
    """Sends an email notification about completed instrument calibrations."""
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


def send_metallurgy_ticket_created_mail(to_emails, cc_emails, bcc_emails, context):
    """Send mail when metallurgy ticket gets created (HTML template)."""
    ticket = context.get("ticket")
    html = render_to_string("emails/metallurgy_ticket_created.html", context)
    subject = (
        f"Metallurgy Ticket Created - {getattr(ticket, 'report_register_no', '-')}"
    )
    _send_mail_one_by_one(
        to_emails, cc_emails, bcc_emails, subject, html, "Metallurgy created mail"
    )


def send_metallurgy_report_pending_approval_mail(
    to_emails, cc_emails, bcc_emails, context
):
    """Send mail when metallurgy inspection report is submitted, pending approval."""
    ticket = context.get("ticket")
    html = render_to_string("emails/metallurgy_report_pending_approval.html", context)
    subject = f"Metallurgy Report Pending Approval - {getattr(ticket, 'report_register_no', '-')}"
    _send_mail_one_by_one(
        to_emails,
        cc_emails,
        bcc_emails,
        subject,
        html,
        "Metallurgy pending approval mail",
    )


def send_metallurgy_report_approved_mail(to_emails, cc_emails, bcc_emails, context):
    """Send one mail per TO recipient when metallurgy report is approved."""
    ticket = context.get("ticket")
    html = render_to_string("emails/metallurgy_report_approved.html", context)
    subject = (
        f"Metallurgy Report Approved - {getattr(ticket, 'report_register_no', '-')}"
    )
    _send_mail_one_by_one(
        to_emails, cc_emails, bcc_emails, subject, html, "Metallurgy approved mail"
    )
