"""This module defines scheduled tasks that run daily or weekly to send email notifications"""

import re

import requests
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.template.loader import render_to_string


def _normalize_email_list(emails):
    """Strip, split on comma/semicolon, keep only valid addresses."""
    if not emails:
        return []
    if isinstance(emails, str):
        emails = re.split(r"[,;]", emails)
    cleaned = []
    for raw in emails:
        addr = (raw or "").strip()
        if not addr:
            continue
        try:
            validate_email(addr)
        except ValidationError:
            print(f"Skipping invalid email address: {addr!r}")
            continue
        if addr not in cleaned:
            cleaned.append(addr)
    return cleaned


def _render_mail_html(template_name, context, fallback_text):
    """Render email HTML; mail API rejects empty body."""
    html = render_to_string(template_name, context).strip()
    if html:
        return html
    print(f"Mail template {template_name} rendered empty; using fallback body")
    return f"<p>{fallback_text}</p>"


def _build_mail_payload(to_addrs, cc_addrs, bcc_addrs, subject, html):
    """Build mail API payload; omit empty cc/bcc (API returns 400 for empty lists)."""
    body = (html or "").strip()
    if not body:
        body = f"<p>{subject}</p>"
    payload = {
        "to": to_addrs,
        "subject": subject,
        "body": body,
        "display_name": "Asset Hub",
    }
    if cc_addrs:
        payload["cc"] = cc_addrs
    if bcc_addrs:
        payload["bcc"] = bcc_addrs
    return payload


def _send_mail_one_by_one(to_emails, cc_emails, bcc_emails, subject, html, log_label):
    """Send one mail per TO recipient (keeps loop behavior consistent)."""
    to_emails = _normalize_email_list(to_emails)
    cc_emails = _normalize_email_list(cc_emails)
    bcc_emails = _normalize_email_list(bcc_emails)
    if not to_emails:
        print(f"{log_label}: skipped — no valid TO recipients")
        return

    headers = {
        "Authorization": f"Secret {settings.MAIL_TOKEN}",
        "Content-Type": "application/json",
    }
    for addr in to_emails:
        per_cc = [e for e in cc_emails if e.lower() != addr.lower()]
        per_bcc = [e for e in bcc_emails if e.lower() != addr.lower()]
        payload = _build_mail_payload([addr], per_cc, per_bcc, subject, html)
        try:
            res = requests.post(
                settings.MAIL_API_URL, headers=headers, json=payload, timeout=10
            )
            if res.status_code >= 400:
                print(f"{log_label} body length:", len(payload.get("body", "")))
            print(f"{log_label}:", addr, res.status_code, res.text)
        except Exception as e:
            print(f"{log_label} error:", addr, str(e))


def _merge_ticket_mail_id_cc(cc_emails, ticket):
    """Append ticket.mail_id to cc list when valid."""
    cc_list = _normalize_email_list(cc_emails)
    ticket_mail = getattr(ticket, "mail_id", None) if ticket else None
    ticket_mail_list = _normalize_email_list([ticket_mail] if ticket_mail else [])
    for addr in ticket_mail_list:
        if addr not in cc_list:
            cc_list.append(addr)
    return cc_list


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
    cc_emails = _merge_ticket_mail_id_cc(cc_emails, ticket)
    reg_no = getattr(ticket, "report_register_no", "-")
    html = _render_mail_html(
        "emails/metallurgy_ticket_created.html",
        context,
        f"Metallurgy ticket {reg_no} was created.",
    )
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
    cc_emails = _merge_ticket_mail_id_cc(cc_emails, ticket)
    reg_no = getattr(ticket, "report_register_no", "-")
    html = _render_mail_html(
        "emails/metallurgy_report_pending_approval.html",
        context,
        f"Metallurgy report {reg_no} is pending approval.",
    )
    subject = f"Metallurgy Report Pending Approval - {reg_no}"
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
    cc_emails = _merge_ticket_mail_id_cc(cc_emails, ticket)
    reg_no = getattr(ticket, "report_register_no", "-")
    html = _render_mail_html(
        "emails/metallurgy_report_approved.html",
        context,
        f"Metallurgy report {reg_no} was approved.",
    )
    subject = f"Metallurgy Report Approved - {reg_no}"
    _send_mail_one_by_one(
        to_emails, cc_emails, bcc_emails, subject, html, "Metallurgy approved mail"
    )


def send_tray_overdue_mail(to, cc, bcc, context):
    """Sends an email notification about overdue tray calibrations."""
    subject = "Overdue Tray Calibrations"
    html_body = render_to_string("emails/traycalib_overdue.html", context)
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
        print("Tray overdue mail:", res.status_code, res.text, context["plant"])
    except Exception as e:
        print("Tray overdue mail error:", str(e), context["plant"])


def send_tray_due_soon_mail(to, cc, bcc, context):
    """Sends an email notification about upcoming tray calibrations."""
    subject = "Tray Calibrations Due Soon"
    html_body = render_to_string("emails/traycalib_duesoon.html", context)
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
        print("Tray due soon mail:", res.status_code, res.text, context["plant"])
    except Exception as e:
        print("Tray due soon mail error:", str(e), context["plant"])


def send_tray_completed_mail(to, cc, bcc, context):
    """Sends an email notification about completed tray calibrations."""
    subject = "Weekly Completed Tray Calibrations"
    html_body = render_to_string("emails/traycalib_completed.html", context)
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
        print("Tray completed mail:", res.status_code, res.text)
    except Exception as e:
        print("Tray completed mail error:", str(e))
