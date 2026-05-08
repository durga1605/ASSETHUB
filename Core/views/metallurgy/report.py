"""Django views for metallurgy ticket and report management."""

import base64
import json
from io import BytesIO
import openpyxl
from openpyxl.drawing.image import Image as XLImage
from PIL import Image as PILImage
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.timezone import now
from django.contrib.auth import logout
from django.views.decorators.csrf import csrf_exempt
from Accounts.models import Employee
from Core.utils.createLog import CreateLog
from ...models.extra import AssetLogs
from ...models.metallurgy import (
    MetallurgyReport,
    MetallurgyTicket,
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
        depth_rows_raw = obs_data.get("depth_values", [])

        pcd_ids = obs_data.get("pcd_ids", [])
        if not pcd_ids:
            pcd_ids = [1]
        pcd_ids = [str(pid) for pid in pcd_ids]

        pcd_headers_map = obs_data.get("pcd_headers", {}) or {}
        pcd_headers = [pcd_headers_map.get(pid, f"PCD {idx + 1}") for idx, pid in enumerate(pcd_ids)]

        depth_rows = []
        for row in depth_rows_raw:
            row_pcd_values = row.get("pcd_values", {})
            if not row_pcd_values:
                row_pcd_values = {pcd_ids[0]: row.get("pcd", "")}

            pcd_list = [row_pcd_values.get(pid, "") for pid in pcd_ids]
            depth_rows.append(
                {
                    "depth": row.get("depth", ""),
                    "pcd_list": pcd_list,
                    "surface": row.get("surface", ""),
                    "core": row.get("core", ""),
                }
            )

        depth_labels = [row.get("depth") for row in depth_rows]
        pcd_values = [row.get("pcd_list", [""])[0] for row in depth_rows]

        return render(
            request,
            "metallurgy/view_report.html",
            {
                "report": report,
                "ticket": ticket,
                "depth_rows": depth_rows,
                "depth_labels": depth_labels,
                "pcd_values": pcd_values,
                "pcd_headers": pcd_headers,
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

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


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

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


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
