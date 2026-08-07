"""Django views for metallurgy ticket and report management."""

import base64
import logging
from io import BytesIO

import qrcode
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from Accounts.models import Employee

from ...models.extra import AssetLogs
from ...models.metallurgy import MetallurgyTicket

logger = logging.getLogger(__name__)


@login_required(login_url="signin")
def qr_reference_list(request):
    """Render list of tickets with QR codes for authorized users."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")
    if user_role in ["1", "2", "3a", "3b", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role in ["2", "4b"]:
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
        else:
            plant_filter = {"plant": employee.plant}
        tickets = (
            MetallurgyTicket.objects.filter(**plant_filter)
            .only(
                "reference_no",
                "report_register_no",
                "qr_generated",
                "part_name",
                "part_number",
                "process",
            )
            .order_by("-id")
        )

        ticket_data = []
        for ticket in tickets:
            if ticket.qr_generated:
                qr_url = request.build_absolute_uri(
                    reverse("fill_metallurgy_form", args=[ticket.report_register_no])
                )
                qr_img = qrcode.make(qr_url)
                buffer = BytesIO()
                qr_img.save(buffer, format="PNG")
                qr_base64 = base64.b64encode(buffer.getvalue()).decode()
            else:
                qr_base64 = None

            ticket_data.append(
                {
                    "reference_no": ticket.reference_no,
                    "report_register_no": ticket.report_register_no,
                    "part_name": ticket.part_name,
                    "part_number": ticket.part_number,
                    "process": ticket.process,
                    "qr_base64": qr_base64,
                }
            )

        return render(
            request, "metallurgy/view_generate_qr.html", {"tickets": ticket_data}
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


def metallurgy_all_tickets(request):
    """View all metallurgy tickets for authorized users."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")
    if user_role in ["1", "2", "3a", "3b", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role in ["2", "4b"]:
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
        else:
            plant_filter = {"plant": employee.plant}
        tickets = (
            MetallurgyTicket.objects.filter(**plant_filter)
            .select_related("report")
            .order_by("-date")
        )

        ticket_data = []
        for ticket in tickets:
            try:
                report = ticket.report
            except MetallurgyTicket.report.RelatedObjectDoesNotExist:
                report = None

            if not report:
                report_status = "Inspection Pending"
                report_ready = False
            elif not report.verified_by:
                report_status = "Verify Pending"
                report_ready = False
            elif not report.approved_by:
                report_status = "Approval Pending"
                report_ready = False
            else:
                report_status = "Report Ready"
                report_ready = True

            ticket_data.append(
                {
                    "id": ticket.id,
                    "date": ticket.date,
                    "report_register_no": ticket.report_register_no,
                    "received_from": ticket.received_from,
                    "part_number": ticket.part_number,
                    "part_name": ticket.part_name,
                    "sampling_qty": ticket.sampling_qty,
                    "reference_no": ticket.reference_no,
                    "process": ticket.process,
                    "status": ticket.status,
                    "report_status": report_status,
                    "report_ready": report_ready,
                }
            )

        return render(
            request,
            "metallurgy/status_tracking_table.html",
            {"tickets": ticket_data},
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


def qr_view(request, report_no):
    """Return QR image for the metallurgy report."""
    edit_url = request.build_absolute_uri(
        reverse("fill_metallurgy_form", args=[report_no])
    )
    logger.info("Generated QR for: %s", edit_url)
    qr = qrcode.make(edit_url)
    buffer = BytesIO()
    qr.save(buffer, format="PNG")
    buffer.seek(0)
    return HttpResponse(buffer.getvalue(), content_type="image/png")


@login_required(login_url="signin")
def generate_qr_page(request, reference_no):
    """Render QR code page and generate QR if needed for authorized users."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    if user_role in ["1", "2", "3a", "3b", "4a", "4b", "4c", "5a", "5b", "6"]:

        ticket = get_object_or_404(MetallurgyTicket, reference_no=reference_no)
        qr_generated = ticket.qr_generated

        if request.GET.get("generate") == "1" and not qr_generated:
            qr_url = request.build_absolute_uri(
                reverse("fill_metallurgy_form", args=[ticket.report_register_no])
            )
            qr_img = qrcode.make(qr_url)
            buffer = BytesIO()
            qr_img.save(buffer, format="PNG")
            qr_base64 = base64.b64encode(buffer.getvalue()).decode()
            ticket.qr_generated = True
            ticket.status = "received"
            ticket.save()
            return render(
                request,
                "metallurgy/qr.html",
                {"ticket": ticket, "qr_generated": True, "qr_base64": qr_base64},
            )

        if qr_generated:
            qr_url = request.build_absolute_uri(
                reverse("fill_metallurgy_form", args=[ticket.report_register_no])
            )
            qr_img = qrcode.make(qr_url)
            buffer = BytesIO()
            qr_img.save(buffer, format="PNG")
            qr_base64 = base64.b64encode(buffer.getvalue()).decode()
            return render(
                request,
                "metallurgy/qr.html",
                {"ticket": ticket, "qr_generated": True, "qr_base64": qr_base64},
            )

        return render(
            request,
            "metallurgy/qr.html",
            {"ticket": ticket, "qr_generated": False},
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")
