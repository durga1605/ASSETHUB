"""Django views for metallurgy ticket and report management."""

import base64
from django.db import IntegrityError
import json
import logging
import traceback
import openpyxl
import qrcode
from io import BytesIO
from datetime import datetime
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.http import HttpResponse, HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.timezone import now
from django.contrib.auth import logout
from django.contrib import messages
from django.views.decorators.csrf import csrf_exempt
from openpyxl.drawing.image import Image as XLImage
from Accounts.models import Employee
from PIL import Image as PILImage
from ..models import (
    AssetLogs,
    MetallurgyReport,
    MetallurgyTicket,
    Specpartmaster,
    ProcessMaster,
    VendorMaster,
)
from Accounts.models import Employee, Plant
from Core.utils.createLog import CreateLog

logger = logging.getLogger(__name__)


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
def metallurgy_dashboard(request):
    """Render the metallurgy dashboard view for authorized users."""

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role in ["2", "4b"]:
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
        else:
            plant_filter = {"plant": employee.plant}

        tickets = MetallurgyTicket.objects.filter(**plant_filter).order_by("-date")
        reports = (
            MetallurgyReport.objects.filter(**plant_filter)
            .select_related("ticket")
            .order_by("-inspected_date")
        )

        total_reports = reports.count()
        solved_tickets = reports.count()

        pending_tickets_count = (
            tickets.filter(status__in=["created", "received"])
            .exclude(pk__in=reports.values_list("ticket_id", flat=True))
            .count()
        )

        one_week_ago = timezone.now().date() - timezone.timedelta(days=7)
        total_tickets = tickets.filter(date__gte=one_week_ago).count()
        new_this_week = total_tickets  # same as total created this week

        created_count = (
            tickets.filter(status="created")
            .exclude(pk__in=reports.values_list("ticket_id", flat=True))
            .count()
        )
        received_count = (
            tickets.filter(status="received")
            .exclude(pk__in=reports.values_list("ticket_id", flat=True))
            .count()
        )

        dates_qs = tickets.order_by("date").values_list("date", flat=True).distinct()
        dates = [d.strftime("%Y-%m-%d") for d in dates_qs]
        report_counts_by_date = [tickets.filter(date=d).count() for d in dates_qs]

        recent_tickets = tickets.order_by("-date")[:8]

        context = {
            "reports": reports,
            "total_reports": total_reports,
            "total_tickets": total_tickets,
            "created_count": created_count,
            "received_count": received_count,
            "solved_tickets": solved_tickets,
            "pending_tickets_count": pending_tickets_count,
            "new_this_week": new_this_week,
            "recent_tickets": recent_tickets,
            "dates_json": json.dumps(dates),
            "counts_json": json.dumps(report_counts_by_date),
        }

        return render(request, "metallurgy/metallurgy_dashboard.html", context)
    else:
        AssetLogs.log(request, "2", "Unauthorized access to metallurgy_dashboard")
        logout(request)
        return redirect("signin")


@login_required(login_url="signin")
def create_ticket(request):
    """Create a new metallurgy ticket if user is authorized."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role == "2":
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
        else:
            plant_filter = {"plant": employee.plant}
        if request.method == "POST":
            try:
                date = request.POST["date"]
                shift = request.POST["shift"]
                received_from = request.POST["received_from"]
                part_number = request.POST["part_number"]
                part_name = request.POST["part_name"]
                sampling_qty = request.POST["sampling_qty"]
                process = request.POST.get("process")
                vendor = request.POST["vendor"]
                batch_number = request.POST.get("batch_number")
                batch_qty = request.POST.get("batch_qty")
                batch_scale = request.POST.get("batch_qty_scale")
                material_grade = request.POST.get("material_grade")
                customer_email = request.POST.get("customer_email")
                spec_surface_min = request.POST.get("spec_surface_min")
                spec_surface_max = request.POST.get("spec_surface_max")
                spec_surface_scale = request.POST.get("spec_surface_scale")
                spec_core_min = request.POST.get("spec_core_min")
                spec_core_max = request.POST.get("spec_core_max")
                spec_core_scale = request.POST.get("spec_core_scale")
                spec_casedepth_min = request.POST.get("spec_casedepth_min")
                spec_casedepth_max = request.POST.get("spec_casedepth_max")
                spec_ecd_scale = request.POST.get("spec_ecd_scale")
                microcase_spec = request.POST.get("microcase_spec")
                microcore_spec = request.POST.get("microcore_spec")
                spec_gbo = request.POST.get("spec_gbo")
                spec_carbide = request.POST.get("spec_carbide")
                part_drawing = request.FILES.get("part_drawing")
                report_register_no = generate_report_no()
                reference_no = generate_reference_no()

                ticket = MetallurgyTicket.objects.create(
                    plant=employee.plant,
                    date=date,
                    shift=shift,
                    received_from=received_from,
                    part_number=part_number,
                    part_name=part_name,
                    sampling_qty=sampling_qty,
                    process=process,
                    vendor_details=vendor,
                    batch_number=batch_number,
                    batch_qty=batch_qty,
                    batch_qty_scale=batch_scale,
                    material_grade=material_grade,
                    customer_email=customer_email,
                    report_register_no=report_register_no,
                    reference_no=reference_no,
                    spec_surface_min=spec_surface_min,
                    spec_surface_max=spec_surface_max,
                    spec_surface_scale=spec_surface_scale,
                    spec_core_min=spec_core_min,
                    spec_core_max=spec_core_max,
                    spec_core_scale=spec_core_scale,
                    spec_casedepth_min=spec_casedepth_min,
                    spec_casedepth_max=spec_casedepth_max,
                    spec_casedepth_scale=spec_ecd_scale,
                    case_micro_spec=microcase_spec,
                    core_micro_spec=microcore_spec,
                    spec_gbo=spec_gbo,
                    spec_carbide=spec_carbide,
                    part_drawing=part_drawing,
                    status="created",
                )

                AssetLogs.log(
                    request, "0", f"created ticket {ticket.report_register_no}"
                )
                return render(
                    request,
                    "metallurgy/create_ticket.html",
                    {
                        "ticket": ticket,
                        "parts": Specpartmaster.objects.filter(**plant_filter),
                    },
                )

            except:
                AssetLogs.log(
                    request, "2", f"Failed to create ticket: {traceback.format_exc()}"
                )
                CreateLog(
                    request, "2", f"Failed to create ticket: {traceback.format_exc()}"
                )
                return render(
                    request,
                    "metallurgy/create_ticket.html",
                    {"error": "Something Went Wrong.."},
                )

        return render(
            request,
            "metallurgy/create_ticket.html",
            {
                "parts": Specpartmaster.objects.filter(**plant_filter),
                "processes": ProcessMaster.objects.filter(**plant_filter),
                "vendors": VendorMaster.objects.filter(**plant_filter),
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


def generate_report_no():
    """Generate the next report register number in the format IRYYYY-XXX."""
    current_year = datetime.now().year
    prefix = f"IR{current_year}"

    # Filter tickets for the current year
    last_ticket = (
        MetallurgyTicket.objects.filter(report_register_no__startswith=prefix)
        .order_by("id")
        .last()
    )

    if not last_ticket:
        next_seq = 1
    else:
        last_no = last_ticket.report_register_no.split("-")[-1]
        next_seq = int(last_no) + 1

    return f"{prefix}-{str(next_seq).zfill(3)}"


def generate_reference_no():
    """Generate the next unique reference number for metallurgy ticket."""
    last_ticket = MetallurgyTicket.objects.order_by("-id").first()
    if not last_ticket or not last_ticket.reference_no:
        return "LGBmtgref001"
    try:
        last_number = int(last_ticket.reference_no.replace("LGBmtgref", ""))
    except ValueError:
        last_number = 0
    new_number = last_number + 1
    return f"LGBmtgref{new_number:03d}"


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
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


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
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


def edit_ticket(request, reference_no):
    """Allow editing of a metallurgy ticket."""
    ticket = get_object_or_404(MetallurgyTicket, reference_no=reference_no)
    if request.method == "POST":
        try:
            ticket.part_number = request.POST["part_number"]
            ticket.part_name = request.POST["part_name"]
            ticket.sampling_qty = request.POST["sampling_qty"]
            ticket.reference_no = request.POST["iom_ref_no"]
            ticket.process = request.POST["process"]
            ticket.vendor_details = request.POST["vendor"]
            ticket.batch_number = request.POST["batch_number"]
            ticket.batch_qty = request.POST["batch_qty"]
            ticket.received_from = request.POST["received_from"]
            ticket.shift = request.POST["shift"]
            ticket.date = request.POST["date"]
            ticket.save()
            CreateLog(request, "1", f"Edited metallurgy ticket {reference_no}")
            return redirect("qr_reference_list")
        except Exception as e:
            CreateLog(
                request,
                "2",
                f"Failed to edit metallurgy ticket {reference_no}: {str(e)}",
            )
            raise
    return render(request, "metallurgy/edit_ticket.html", {"ticket": ticket})


@login_required(login_url="signin")
def fill_metallurgy_form(request, report_register_no):
    """Handle filling out the metallurgy form for authorized users."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    if user_role in ["1", "2", "3a", "3b", "4a", "4b", "4c", "5a", "5b", "6"]:

        ticket = get_object_or_404(
            MetallurgyTicket, report_register_no=report_register_no.strip()
        )

        if request.method == "POST":
            try:
                case_depths = [
                    "0.05",
                    "0.10",
                    "0.20",
                    "0.30",
                    "0.40",
                    "0.50",
                    "0.60",
                    "0.70",
                ]
                observation_table = {
                    "depth_values": [],
                    "case_micro": request.POST.get("obs_case_micro", ""),
                    "core_micro": request.POST.get("obs_core_micro", ""),
                    "gbo": request.POST.get("obs_gbo", ""),
                    "carbide": request.POST.get("obs_carbide", ""),
                }

                """
                >>> Modified Specification

                """
                specification = {
                    "spec_surface_scale": request.POST.get("spec_surface_scale", ""),
                    "spec_core_scale": request.POST.get("spec_core_scale", ""),
                    "spec_casedepth_scale": request.POST.get(
                        "spec_casedepth_scale", ""
                    ),
                    "case_micro_spec": request.POST.get("case_micro_spec", ""),
                    "core_micro_spec": request.POST.get("core_micro_spec", ""),
                    "spec_gbo": request.POST.get("spec_gbo", ""),
                    "spec_carbide": request.POST.get("spec_carbide", ""),
                }

                def safe_split(value):
                    try:
                        parts = [p.strip() for p in str(value).split("-")]
                        return (parts[0], parts[1]) if len(parts) == 2 else ("", "")
                    except:
                        return "", ""

                ticket.spec_surface_min, ticket.spec_surface_max = safe_split(
                    specification["spec_surface_scale"]
                )
                ticket.spec_core_min, ticket.spec_core_max = safe_split(
                    specification["spec_core_scale"]
                )
                ticket.spec_casedepth_min, ticket.spec_casedepth_max = safe_split(
                    specification["spec_casedepth_scale"]
                )

                ticket.case_micro_spec = specification["case_micro_spec"]
                ticket.core_micro_spec = specification["core_micro_spec"]
                ticket.spec_gbo = specification["spec_gbo"]
                ticket.spec_carbide = specification["spec_carbide"]
                ticket.save()

                # Process static depth values
                for idx, depth in enumerate(case_depths, start=1):
                    observation_table["depth_values"].append(
                        {
                            "depth": depth,
                            "pcd": request.POST.get(
                                f"pcd_{depth.replace('.', '')}", ""
                            ),
                            "surface": request.POST.get(f"s{idx}", ""),
                            "core": request.POST.get(f"r{idx}", ""),
                        }
                    )

                # Look for any pcd_X_X inputs that aren't in our static list
                for key, value in request.POST.items():
                    if key.startswith("pcd_") and key not in [
                        f"pcd_{depth.replace('.', '')}" for depth in case_depths
                    ]:
                        # Extract depth from key (e.g., "pcd_0_8" -> "0.8")
                        depth = key.replace("pcd_", "").replace("_", ".")
                        sample_index = key.replace("pcd_", "")

                        observation_table["depth_values"].append(
                            {
                                "depth": depth,
                                "pcd": value,
                                "surface": request.POST.get(f"s{sample_index}", ""),
                                "core": request.POST.get(f"r{sample_index}", ""),
                            }
                        )

                # Sort all depth values by depth
                observation_table["depth_values"].sort(key=lambda x: float(x["depth"]))

                pcd_values = [row["pcd"] for row in observation_table["depth_values"]]

                MetallurgyReport.objects.update_or_create(
                    plant=employee.plant,
                    ticket=ticket,
                    defaults={
                        "surface_hardness": request.POST.get("obs_surface", ""),
                        "core_hardness": request.POST.get("obs_core", ""),
                        "effective_case_depth": request.POST.get("obs_depth", ""),
                        "observation_table": observation_table,
                        "micro_photo_case": request.FILES.get("micro_photo_case"),
                        "micro_photo_core": request.FILES.get("micro_photo_core"),
                        "micro_other": request.FILES.get("micro_photo_scale"),
                        "case_micro": request.POST.get("case_micro", ""),
                        "core_micro": request.POST.get("core_micro", ""),
                        "gbo": request.POST.get("gbo_micro", ""),
                        "remarks": request.POST.get("remarks", ""),
                        "disposition": request.POST.get("disposition", ""),
                        "checked_by": request.user.get_full_name()
                        or request.user.username,
                        "verified_by": request.POST.get("verified_by", ""),
                        "approved_by": request.POST.get("approved_by", ""),
                        "instruments_used": request.POST.getlist("instruments_used"),
                        "submitted_by": (
                            request.user.username
                            if request.user.is_authenticated
                            else "Operator"
                        ),
                    },
                )

                # Update ticket status
                ticket.inspected_by = (
                    request.user.get_full_name() or request.user.username
                )
                ticket.status = "solved"
                ticket.save(update_fields=["inspected_by", "status"])
                return redirect("solve_metallurgy_ticket")
            except:
                AssetLogs.log(
                    request,
                    "2",
                    f"Error saving metallurgy form {traceback.format_exc()}",
                )
                CreateLog(
                    request,
                    "2",
                    f"Error saving metallurgy form {traceback.format_exc()}",
                )
                return HttpResponseBadRequest("Error saving data")

        return render(
            request,
            "metallurgy_operator/metallurgy_operator.html",
            {
                "ticket": ticket,
                "today": timezone.now(),
                "instrument_choices": [
                    "Rockwell Hardness Tester-Saroj-Twin",
                    "Digital Rockwell Hardness Tester",
                    "Microscope-Leica-DM2700M",
                    "Vickers Hardness Tester",
                    "Micro Vickers Hardness Tester-HT-106",
                    "Auto Micro Vickers Hardness Tester-HT-163",
                ],
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


def view_ticket(request, report_register_no):
    """View the ticket and its related reports."""
    ticket = get_object_or_404(MetallurgyTicket, report_register_no=report_register_no)
    results = MetallurgyReport.objects.filter(ticket=ticket)
    return render(
        request, "metallurgy/view_ticket.html", {"ticket": ticket, "results": results}
    )


@login_required(login_url="signin")
@require_http_methods(["GET", "POST"])
def view_metallurgy_report(request, report_register_no):
    """View and update the metallurgy report for authorized users."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id

    if user_role in ["1", "2", "3a", "3b", "4a", "4b", "4c", "5a", "5b", "6"]:

        report = get_object_or_404(
            MetallurgyReport, ticket__report_register_no=report_register_no
        )
        ticket = report.ticket

        if request.method == "POST":

            # Handle Verify-only submission
            if "verified_by" in request.POST:
                report.verified_by = request.POST["verified_by"].strip()
                report.save()
                return redirect(
                    "view_metallurgy_report", report_register_no=report_register_no
                )

            # Handle Approve-only submission
            if "approved_by" in request.POST:
                report.approved_by = request.POST["approved_by"].strip()
                report.save()
                return redirect(
                    "view_metallurgy_report", report_register_no=report_register_no
                )

            # Full form submission
            report.surface_hardness = request.POST.get("obs_surface", "").strip()
            report.core_hardness = request.POST.get("obs_core", "").strip()
            report.effective_case_depth = request.POST.get(
                "effective_case_depth", ""
            ).strip()

            report.case_micro = request.POST.get("case_micro", "").strip()
            report.core_micro = request.POST.get("core_micro", "").strip()
            report.gbo = request.POST.get("gbo", "").strip()
            report.carbide = request.POST.get("carbide", "").strip()

            report.disposition = request.POST.get("disposition", "In Progress").strip()
            report.remarks = request.POST.get("remarks", "").strip()

            # Uploaded images
            if "micro_photo_case" in request.FILES:
                report.micro_photo_case = request.FILES["micro_photo_case"]
            if "micro_photo_core" in request.FILES:
                report.micro_photo_core = request.FILES["micro_photo_core"]
            if "micro_other" in request.FILES:
                report.micro_other = request.FILES["micro_other"]

            # Depth-wise observation table
            depth_values = []
            index = 0
            while True:
                depth = request.POST.get(f"depth_{index}")
                pcd = request.POST.get(f"pcd_{index}")
                surface = request.POST.get(f"surface_{index}")
                core = request.POST.get(f"core_{index}")
                if not any([depth, pcd, surface, core]):
                    break
                depth_values.append(
                    {
                        "depth": depth.strip(),
                        "pcd": pcd.strip(),
                        "surface": surface.strip(),
                        "core": core.strip(),
                    }
                )
                index += 1

            report.observation_table = {
                "depth_values": depth_values,
                "case_micro": report.case_micro,
                "core_micro": report.core_micro,
                "gbo": report.gbo,
                "carbide": report.carbide,
            }

            report.instruments_used = request.POST.getlist("instruments_used")
            report.inspected_date = now()
            report.submitted_by = (
                request.user.username if request.user.is_authenticated else "Unknown"
            )

            try:
                report.save()
                CreateLog(
                    request,
                    "1",
                    f"Updated metallurgy report for ticket {report_register_no}",
                )
            except Exception as e:
                print("Save failed:", e)
                CreateLog(
                    request,
                    "2",
                    f"Failed to save metallurgy report for ticket {report_register_no}: {str(e)}",
                )

            return redirect("metallurgy_dashboard")

        # GET mode
        obs_data = report.observation_table or {}
        depth_rows = obs_data.get("depth_values", [])
        depth_labels = [row.get("depth") for row in depth_rows]
        pcd_values = [row.get("pcd") for row in depth_rows]

        return render(
            request,
            "metallurgy/view_report.html",
            {
                "report": report,
                "ticket": ticket,
                "depth_rows": depth_rows,
                "depth_labels": depth_labels,
                "pcd_values": pcd_values,
                "case_micro": obs_data.get("case_micro", "-"),
                "core_micro": obs_data.get("core_micro", "-"),
                "gbo": obs_data.get("gbo", "-"),
                "carbide": obs_data.get("carbide", "-"),
                "instrument_table": report.instruments_used or [],
                "instrument_choices": [
                    "Rockwell Hardness Tester-Saroj-Twin",
                    "Digital Rockwell Hardness Tester",
                    "Microscope-Leica-DM2700M",
                    "Vickers Hardness Tester",
                    "Micro Vickers Hardness Tester-HT-106",
                    "Auto Micro Vickers Hardness Tester-HT-163",
                ],
                "user_role": user_role,
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


@csrf_exempt
def save_metallurgy_sheet(request):
    """Save the metallurgy test sheet JSON data."""
    if request.method == "POST":
        data = json.loads(request.body)
        report_no = data.get("report_no")
        sheet_json = data.get("sheet_data")

        try:
            ticket = MetallurgyTicket.objects.get(report_register_no=report_no)
            ticket.sheet_json = sheet_json
            ticket.save()
            CreateLog(request, "1", f"Saved metallurgy sheet for ticket {report_no}")
            return JsonResponse({"message": "Sheet saved successfully!"})
        except MetallurgyTicket.DoesNotExist:
            CreateLog(request, "2", f"Ticket not found for sheet save: {report_no}")
            return JsonResponse({"message": "Ticket not found."}, status=404)
    return JsonResponse({"message": "Invalid request"}, status=400)


@login_required(login_url="signin")
def inspector_dashboard(request):
    """View verified metallurgy reports with linked ticket details for inspectors."""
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
        reports = (
            MetallurgyReport.objects.select_related("ticket")
            .filter(**plant_filter, ticket__status="solved")
            .order_by("-ticket__id")
        )

        return render(
            request,
            "metallurgy_operator/metallury_inspector.html",
            {"reports": reports},
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to inspector_dashboard")
        logout(request)
        return redirect("signin")


@csrf_exempt
@login_required
def verify_ticket(request, report_register_no):
    """AJAX: Verify a metallurgy ticket and update its status."""
    if request.method == "POST":
        ticket = get_object_or_404(
            MetallurgyTicket, report_register_no=report_register_no
        )
        report = getattr(ticket, "report", None)

        verified_by = request.user.get_full_name() or request.user.username

        ticket.verified_by = verified_by
        ticket.save(update_fields=["verified_by"])

        if report:
            report.verified_by = verified_by
            report.save(update_fields=["verified_by"])

        return JsonResponse({"status": "success", "verified_by": verified_by})

    return JsonResponse({"status": "error", "message": "Invalid request"}, status=400)


@csrf_exempt
@login_required
def approve_ticket(request, report_register_no):
    """Approve a metallurgy ticket and update its status."""
    ticket = get_object_or_404(MetallurgyTicket, report_register_no=report_register_no)
    report = getattr(ticket, "report", None)

    if request.method == "POST":
        approved_by = request.user.get_full_name() or request.user.username

        # Update ticket
        ticket.approved_by = approved_by
        ticket.save(update_fields=["approved_by"])

        # Update linked report
        if report:
            report.approved_by = approved_by
            report.save(update_fields=["approved_by"])

        return JsonResponse({"status": "success", "approved_by": approved_by})

    return JsonResponse({"status": "error", "message": "Invalid request"}, status=400)


@csrf_exempt
def export_metallurgy_excel(request, report_register_no):
    """Export metallurgy report to Excel file."""
    report = get_object_or_404(
        MetallurgyReport, ticket__report_register_no=report_register_no
    )

    observation_data = report.observation_table or {}
    depth_rows = observation_data.get("depth_values", [])

    # Parse chart image from POST
    chart_image_data = None
    if request.method == "POST":

        data = json.loads(request.body)
        chart_base64 = data.get("chart")
        if chart_base64:
            chart_image_data = base64.b64decode(chart_base64.split(",")[1])

    # Create workbook
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Metallurgy Report"

    # HEADER
    ws.merge_cells("A1:H1")
    ws["A1"] = "L.G. BALAKRISHNAN & BROS LTD"
    ws.merge_cells("A2:H2")
    ws["A2"] = "METALLURGICAL REPORT"

    row = 4
    # BASIC INFO
    ws.append(
        [
            f"Vendor: {report.ticket.vendor_details}",
            f"HT Batch No: {report.ticket.batch_number}",
            f"Report No: {report.ticket.report_register_no}",
        ]
    )
    ws.append(
        [
            f"Part Number: {report.ticket.part_number}",
            f"Process: {report.ticket.process}",
            f"HT Date: {report.ticket.date}",
        ]
    )
    ws.append(
        [
            f"Part Name: {report.ticket.part_name}",
            f"Sampling Qty: {report.ticket.sampling_qty}",
            f"IOM Ref No: {report.ticket.reference_no}",
        ]
    )
    ws.append([f"Shift: {report.ticket.shift}"])

    row = ws.max_row + 2

    # SUMMARY TABLE HEADER
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=8)
    ws.cell(row=row, column=1).value = "SUMMARY OF REPORT"
    row += 1

    summary_headers = [
        "PARAMETER",
        "Surface (HRA)",
        "Core (HV)",
        "Effective Case Depth",
        "CASE MICRO",
        "CORE MICRO",
        "GBO",
        "CARBIDE",
    ]
    ws.append(summary_headers)

    ws.append(
        [
            "SPECIFICATION",
            "77 ~ 83",
            "300 ~ 450",
            "0.5 ~ 0.8",
            "Fine Tempered Martensite + RA <10%",
            "Low Carbon Martensite + Bainite",
            "20µm Max",
            "No Carbide, 5% in globule form allowed",
        ]
    )
    ws.append(
        [
            "OBSERVATION",
            report.surface_hardness,
            report.core_hardness,
            report.effective_case_depth,
            report.observation_table.get("case_micro", "-"),
            report.observation_table.get("core_micro", "-"),
            report.observation_table.get("gbo", "-"),
            report.observation_table.get("carbide", "-"),
        ]
    )

    row = ws.max_row + 2

    # OBSERVATION TABLE
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=6)
    ws.cell(row=row, column=1).value = "OBSERVATION"
    row += 1

    ws.append(
        ["CASE DEPTH (mm)", "PCD", "SURFACE HARDNESS (HRA)", "", "CORE HARDNESS HV", ""]
    )
    for idx, r in enumerate(depth_rows, 1):
        ws.append(
            [
                r.get("depth"),
                r.get("pcd"),
                f"S{idx}",
                r.get("surface"),
                f"R{idx}" if r.get("core") else "",
                r.get("core"),
            ]
        )
    ws.append(["Effective Case Depth (mm)", report.effective_case_depth])

    row = ws.max_row + 2

    # MICROSTRUCTURE OBSERVATION
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=3)
    ws.cell(row=row, column=1).value = "MICROSTRUCTURE OBSERVATION"
    row += 1
    ws.append(["Disposition", report.disposition])
    ws.append(["Remarks", report.remarks or "-"])
    row = ws.max_row + 2
    ws.append(
        [
            "Checked By",
            report.checked_by,
            "Verified By",
            report.verified_by,
            "Approved By",
            report.approved_by,
        ]
    )

    # Add chart image at bottom
    if chart_image_data:
        chart_img = PILImage.open(BytesIO(chart_image_data))
        chart_path = BytesIO()
        chart_img.save(chart_path, format="PNG")
        chart_path.seek(0)
        excel_img = XLImage(chart_path)
        ws.add_image(excel_img, f"A{ws.max_row + 3}")

    # Response
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = (
        f'attachment; filename="Metallurgy_Report_{report_register_no}.xlsx"'
    )
    wb.save(response)
    return response


@login_required(login_url="signin")
def solve_metallurgy_ticket(request):
    """Display and handle selection of metallurgy tickets for solving."""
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
        tickets = MetallurgyTicket.objects.all().order_by("-id")
        tickets = MetallurgyTicket.objects.filter(
            **plant_filter, status__in=["created", "received"]
        )
        if request.method == "POST":
            selected_ref = request.POST.get("reference_no")
            if selected_ref:
                return redirect("fill_metallurgy_form", report_register_no=selected_ref)

        return render(
            request,
            "metallurgy_operator/solve_ticket_refernce.html",
            {"tickets": tickets},
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


def metallurgy_all_tickets(request):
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
        tickets = MetallurgyTicket.objects.filter(**plant_filter).order_by("-date")

        return render(
            request, "metallurgy/status_tracking_table.html", {"tickets": tickets}
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


def part_master_page(request):
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["1", "2", "3a", "3b", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role in ["2", "4b"]:
            if not selected_plant:
                return redirect("select_plant")
            plant_obj = Plant.objects.get(code=selected_plant)
            plant_filter = {"plant": plant_obj}
        else:
            plant_obj = employee.plant
            plant_filter = {"plant": plant_obj}

        if request.method == "POST":
            part_id = request.POST.get("part_id")
            part_no = request.POST.get("part_no")

            existing_query = Specpartmaster.objects.filter(
                **plant_filter, part_no=part_no
            )
            if part_id and part_id.strip():
                existing_query = existing_query.exclude(id=part_id)

            existing_part = existing_query.first()
            if existing_part:
                messages.error(
                    request,
                    f"Part No '{part_no}' already exists for this plant. Please use a different Part No.",
                )
                parts = Specpartmaster.objects.filter(**plant_filter).order_by("-id")
                return render(
                    request, "metallurgy/spec_partno_master.html", {"parts": parts}
                )

            if part_id and part_id.strip():
                part = Specpartmaster.objects.filter(**plant_filter, id=part_id).first()
                action = "updated"
            else:
                part = Specpartmaster()
                action = "created"

            part.plant = plant_obj
            part.part_no = part_no
            part.part_name = request.POST.get("part_name")
            part.surface_min = request.POST.get("surface_min") or None
            part.surface_max = request.POST.get("surface_max") or None
            part.core_min = request.POST.get("core_min") or None
            part.core_max = request.POST.get("core_max") or None
            part.ecd_min = request.POST.get("ecd_min") or None
            part.ecd_max = request.POST.get("ecd_max") or None
            part.case_micro = request.POST.get("case_micro")
            part.core_micro = request.POST.get("core_micro")
            part.gbo = request.POST.get("gbo")
            part.carbide = request.POST.get("carbide")

            try:
                part.save()
            except IntegrityError as e:
                if "duplicate key" in str(e).lower():
                    messages.error(
                        request,
                        f"Part No '{part_no}' already exists. Please use a different Part No.",
                    )
                    parts = Specpartmaster.objects.filter(**plant_filter).order_by(
                        "-id"
                    )
                    return render(
                        request, "metallurgy/spec_partno_master.html", {"parts": parts}
                    )
                raise

            messages.success(
                request, f"Part {part.part_no} has been {action} successfully!"
            )
            return redirect("part_master_page")

        parts = Specpartmaster.objects.filter(**plant_filter).order_by("-id")
        return render(request, "metallurgy/spec_partno_master.html", {"parts": parts})
    else:
        AssetLogs.log(request, "2", "Unauthorized access to part_master_page")
        logout(request)
        return redirect("signin")


def delete_part_master(request, id):
    part = Specpartmaster.objects.get(id=id)
    part_no = part.part_no
    part.delete()
    messages.success(request, f"Part {part_no} has been deleted successfully!")
    return redirect("part_master_page")


def process_master_page(request):
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role in ["2", "4b"]:
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
            plant_code = selected_plant
        else:
            plant_filter = {"plant": employee.plant}
            plant_code = employee.plant.code

        if request.method == "POST":
            process_id = request.POST.get("process_id")
            process_name = request.POST.get("process_name")

            if process_id:
                process = ProcessMaster.objects.get(id=process_id)
                process.process_name = process_name
                process.save()
                messages.success(request, "Process updated successfully!")
            else:
                try:
                    ProcessMaster.objects.create(
                        plant=employee.plant,
                        process_name=process_name,
                    )
                    messages.success(request, "Process created successfully!")
                except IntegrityError:
                    messages.error(request, "Process already exists for this plant!")
            return redirect("process_master_page")

        processes = ProcessMaster.objects.filter(**plant_filter).order_by("-id")
        return render(
            request, "metallurgy/process_master.html", {"processes": processes}
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to process_master_page")
        logout(request)
        return redirect("signin")


def delete_process_master(request, id):
    process = ProcessMaster.objects.get(id=id)
    process_name = process.process_name
    process.delete()
    messages.success(request, f"Process {process_name} has been deleted successfully!")
    return redirect("process_master_page")


def vendor_master_page(request):
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role in ["2", "4b"]:
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
            plant_code = selected_plant
        else:
            plant_filter = {"plant": employee.plant}
            plant_code = employee.plant.code

        if request.method == "POST":
            vendor_id = request.POST.get("vendor_id")
            vendor_name = request.POST.get("vendor_name")

            if vendor_id:
                vendor = VendorMaster.objects.get(id=vendor_id)
                vendor.vendor_name = vendor_name
                vendor.save()
                messages.success(request, "Vendor updated successfully!")
            else:
                try:
                    VendorMaster.objects.create(
                        plant=employee.plant,
                        vendor_name=vendor_name,
                    )
                    messages.success(request, "Vendor created successfully!")
                except IntegrityError:
                    messages.error(request, "Vendor already exists for this plant!")
            return redirect("vendor_master_page")

        vendors = VendorMaster.objects.filter(**plant_filter).order_by("-id")
        return render(request, "metallurgy/vendor_master.html", {"vendors": vendors})
    else:
        AssetLogs.log(request, "2", "Unauthorized access to vendor_master_page")
        logout(request)
        return redirect("signin")


def delete_vendor_master(request, id):
    vendor = VendorMaster.objects.get(id=id)
    vendor_name = vendor.vendor_name
    vendor.delete()
    messages.success(request, f"Vendor {vendor_name} has been deleted successfully!")
    return redirect("vendor_master_page")
