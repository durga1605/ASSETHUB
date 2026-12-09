"""Django views for metallurgy ticket and report management."""

import base64
import logging
from io import BytesIO

import qrcode
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.db import DatabaseError, transaction
from django.db.models import Q
from django.http import Http404, HttpResponse, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from Accounts.models import Employee

from ...models.extra import AssetLogs
from ...models.metallurgy import MetallurgyReport, MetallurgyTicket
from .met_extras import (
    can_manage_metallurgy_tickets,
    employee_is_metallurgy_admin,
    get_report_workflow,
)

logger = logging.getLogger(__name__)

TICKET_ATTACHMENT_FIELDS = ("report_pdf", "qr_code_image", "part_drawing")
REPORT_ATTACHMENT_FIELDS = (
    "micro_photo_case",
    "micro_photo_core",
    "micro_other",
    "micro_nmtp",
)


def _collect_ticket_attachments(ticket):
    """Return unique storage/name pairs referenced by a ticket and its report."""
    attachments = {}
    report = getattr(ticket, "report", None)

    for owner, field_names in (
        (ticket, TICKET_ATTACHMENT_FIELDS),
        (report, REPORT_ATTACHMENT_FIELDS),
    ):
        if owner is None:
            continue
        for field_name in field_names:
            field_file = getattr(owner, field_name, None)
            if field_file and field_file.name:
                attachments[(id(field_file.storage), field_file.name)] = (
                    field_file.storage,
                    field_file.name,
                )

    return list(attachments.values())


def _attachment_is_referenced(file_name):
    ticket_fields = (
        Q(report_pdf=file_name)
        | Q(qr_code_image=file_name)
        | Q(part_drawing=file_name)
    )
    if MetallurgyTicket.objects.filter(ticket_fields).exists():
        return True

    report_fields = (
        Q(micro_photo_case=file_name)
        | Q(micro_photo_core=file_name)
        | Q(micro_other=file_name)
        | Q(micro_nmtp=file_name)
    )
    return MetallurgyReport.objects.filter(report_fields).exists()


def _delete_unreferenced_attachments(attachments):
    failed_files = []
    for storage, file_name in attachments:
        if _attachment_is_referenced(file_name):
            continue
        try:
            storage.delete(file_name)
        except OSError:
            logger.exception(
                "Could not remove unreferenced metallurgy file %s",
                file_name,
            )
            failed_files.append(file_name)
    return failed_files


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


@login_required(login_url="signin")
def metallurgy_all_tickets(request):
    """View all metallurgy tickets for authorized users."""
    employee = Employee.objects.select_related("role").get(
        employee_code=request.user
    )
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")
    is_admin = employee_is_metallurgy_admin(employee)
    if user_role in ["1", "2", "3a", "3b", "4a", "4b", "4c", "5a", "5b", "6"] or is_admin:
        if is_admin:
            plant_filter = {}
        elif user_role in ["2", "4b"]:
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
        else:
            plant_filter = {"plant": employee.plant}
        tickets = (
            MetallurgyTicket.objects.filter(**plant_filter)
            .select_related("report")
            .order_by("-ticket_created_at", "-id")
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
            else:
                workflow_status = get_report_workflow(report)["status"]
                if workflow_status in {"SUBMITTED", "RESUBMITTED"}:
                    report_status = "Verify Pending"
                    report_ready = False
                elif workflow_status == "REJECTED":
                    report_status = "Operator Correction Pending"
                    report_ready = False
                elif workflow_status == "VERIFIED":
                    report_status = "Approval Pending"
                    report_ready = False
                elif workflow_status == "APPROVED":
                    report_status = "Report Ready"
                    report_ready = True
                else:
                    report_status = "Inspection Pending"
                    report_ready = False

            ticket_data.append(
                {
                    "id": ticket.id,
                    "date": ticket.date,
                    "ticket_created_at": (
                        ticket.ticket_created_at.isoformat()
                        if ticket.ticket_created_at
                        else ""
                    ),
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
            {
                "tickets": ticket_data,
                "can_manage_tickets": can_manage_metallurgy_tickets(employee),
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


@login_required(login_url="signin")
@require_POST
def delete_metallurgy_ticket(request, ticket_id):
    """Delete an authorized metallurgy ticket and its cascading report row."""
    logger.warning(
        "METALLURGY DELETE VIEW ENTERED: user=%s ticket_id=%s",
        request.user,
        ticket_id,
    )
    wants_json = (
        request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or "application/json" in request.headers.get("Accept", "")
    )
    employee = (
        Employee.objects.filter(employee_code=request.user)
        .select_related("role", "plant")
        .first()
    )
    allowed = can_manage_metallurgy_tickets(employee)
    logger.warning(
        "METALLURGY DELETE AUTH CHECK: "
        "username=%s employee=%s role=%r allowed=%s",
        request.user,
        getattr(employee, "employee_code", None),
        getattr(getattr(employee, "role", None), "role_name", None),
        allowed,
    )
    if not allowed:
        if wants_json:
            return JsonResponse(
                {
                    "success": False,
                    "message": "You are not allowed to delete metallurgy tickets.",
                },
                status=403,
            )
        return HttpResponseForbidden(
            "You are not allowed to delete metallurgy tickets."
        )

    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")
    if user_role in ["2", "4b"]:
        if not selected_plant:
            if wants_json:
                return JsonResponse(
                    {
                        "success": False,
                        "message": "Select a plant before deleting a ticket.",
                    },
                    status=403,
                )
            return HttpResponseForbidden(
                "Select a plant before deleting a ticket."
            )
        plant_filter = {"plant__code": selected_plant}
    else:
        plant_filter = {"plant": employee.plant}

    report_register_no = None
    cleanup_failures = []
    try:
        with transaction.atomic():
            ticket = get_object_or_404(
                MetallurgyTicket.objects.select_for_update().filter(**plant_filter),
                pk=ticket_id,
            )
            report_register_no = ticket.report_register_no
            attachments = _collect_ticket_attachments(ticket)
            ticket.delete()
            AssetLogs.log(
                request,
                "1",
                f"Deleted metallurgy ticket {report_register_no}",
            )
            if attachments:
                transaction.on_commit(
                    lambda: cleanup_failures.extend(
                        _delete_unreferenced_attachments(attachments)
                    )
                )
    except Http404:
        if wants_json:
            return JsonResponse(
                {
                    "success": False,
                    "message": "The metallurgy ticket was not found.",
                },
                status=404,
            )
        raise
    except DatabaseError:
        logger.exception(
            "Failed to delete metallurgy ticket id=%s by user=%s",
            ticket_id,
            request.user,
        )
        if wants_json:
            return JsonResponse(
                {
                    "success": False,
                    "message": "The metallurgy ticket could not be deleted.",
                },
                status=500,
            )
        messages.error(request, "The metallurgy ticket could not be deleted.")
        return redirect("metallurgy_all_tickets")

    if wants_json:
        result = {
            "success": True,
            "message": f"Metallurgy ticket {report_register_no} was deleted.",
        }
        if cleanup_failures:
            result["warning"] = (
                "The ticket was deleted, but one or more uploaded files could not "
                "be removed. Please contact support."
            )
        return JsonResponse(result)

    messages.success(
        request,
        "Metallurgy ticket "
        f"{report_register_no} was deleted. Any associated report was also deleted.",
    )
    return redirect("metallurgy_all_tickets")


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
