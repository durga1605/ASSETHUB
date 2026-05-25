"""Django views for metallurgy ticket and report management."""

import base64
import json
import re
from io import BytesIO
import openpyxl
from openpyxl import styles as openpyxl_styles
from openpyxl.drawing.image import Image as XLImage
from PIL import Image as PILImage
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.timezone import now
from django.contrib.auth import logout
from Accounts.models import Employee
from Core.utils.createLog import CreateLog
from Core.trigger import (
    notify_metallurgy_report_approved,
    notify_metallurgy_report_pending,
)
from ...models.extra import AssetLogs
from ...models.metallurgy import (
    MetallurgyReport,
    MetallurgyTicket,
    MetallurgyUserMaster,
    Specpartmaster,
)
from .masters import approval_users_qs_for_ticket
from .met_extras import build_filter_from_ticket


def _depth_slug(depth_val):
    """Match operator input names: 0.05 -> pcd_005_1 style slug."""
    try:
        return f"{float(str(depth_val).strip()):.2f}".replace(".", "")
    except (ValueError, TypeError):
        return re.sub(r"[^\w]", "_", str(depth_val))


def _effective_case_depth_as_map(obs_data, pcd_ids):
    """Normalize stored ECD to a dict keyed by pcd id string."""
    raw = obs_data.get("effective_case_depth") if obs_data else None
    pcd_ids = [str(p) for p in (pcd_ids or ["1"])]
    out = {pid: "" for pid in pcd_ids}
    if raw is None:
        return out
    if isinstance(raw, dict):
        for pid in pcd_ids:
            out[pid] = str(raw.get(pid, "") or "").strip()
        return out
    if pcd_ids:
        out[pcd_ids[0]] = str(raw).strip()
    return out


def _infer_pcd_ids_from_rows(depth_rows_raw):
    """Recover column ids from saved depth_values when pcd_ids missing."""
    for row in depth_rows_raw or []:
        pv = row.get("pcd_values") or {}
        if pv:
            try:
                return sorted([str(k) for k in pv.keys()], key=int)
            except ValueError:
                return sorted([str(k) for k in pv.keys()])
    return []


def _ticket_master_fallback(ticket):
    """Return display-friendly ticket values using part master"""
    if not ticket or not ticket.part_number:
        return ticket

    master_filter = build_filter_from_ticket(ticket)
    if not master_filter:
        return ticket

    part_master = Specpartmaster.objects.filter(
        **master_filter,
        part_no__iexact=ticket.part_number,
    ).first()
    if not part_master and ticket.customer_part_no:
        part_master = Specpartmaster.objects.filter(
            **master_filter,
            customer_part_no__iexact=ticket.customer_part_no,
        ).first()

    if not part_master:
        return ticket

    def safe_val(value):
        return "" if value is None else str(value)

    ticket.part_name = ticket.part_name or part_master.part_name
    ticket.customer_name = ticket.customer_name or part_master.customer_name
    ticket.customer_part_no = ticket.customer_part_no or part_master.customer_part_no
    ticket.spec_surface_min = ticket.spec_surface_min or safe_val(
        part_master.surface_min
    )
    ticket.spec_surface_max = ticket.spec_surface_max or safe_val(
        part_master.surface_max
    )
    ticket.spec_core_min = ticket.spec_core_min or safe_val(part_master.core_min)
    ticket.spec_core_max = ticket.spec_core_max or safe_val(part_master.core_max)
    ticket.spec_casedepth_min = ticket.spec_casedepth_min or safe_val(
        part_master.ecd_min
    )
    ticket.spec_casedepth_max = ticket.spec_casedepth_max or safe_val(
        part_master.ecd_max
    )
    ticket.case_micro_spec = ticket.case_micro_spec or part_master.case_micro
    ticket.core_micro_spec = ticket.core_micro_spec or part_master.core_micro
    ticket.spec_gbo = ticket.spec_gbo or part_master.gbo
    ticket.spec_carbide = ticket.spec_carbide or part_master.carbide

    return ticket


def _build_observation_context(report):
    """Shared GET context for observation table + dynamic PCD columns."""
    obs_data = report.observation_table or {}
    depth_rows_raw = obs_data.get("depth_values", [])

    pcd_ids = obs_data.get("pcd_ids") or []
    if not pcd_ids:
        pcd_ids = _infer_pcd_ids_from_rows(depth_rows_raw)
    if not pcd_ids:
        pcd_ids = ["1"]
    pcd_ids = [str(pid) for pid in pcd_ids]

    pcd_headers_map = obs_data.get("pcd_headers", {}) or {}
    pcd_headers = [
        pcd_headers_map.get(pid, f"PCD {idx + 1}") for idx, pid in enumerate(pcd_ids)
    ]
    primary_pcd_id = pcd_ids[0]

    master_spec_ecd = ""
    if report.ticket.spec_casedepth_min and report.ticket.spec_casedepth_max:
        master_spec_ecd = (
            f"{report.ticket.spec_casedepth_min}-{report.ticket.spec_casedepth_max}"
        )

    ecd_map = _effective_case_depth_as_map(obs_data, pcd_ids)

    spec_ecd_map = obs_data.get("spec_case_depth") or {}
    if isinstance(spec_ecd_map, str):
        spec_ecd_map = {}

    pcd_columns = []
    for idx, pid in enumerate(pcd_ids):
        label = pcd_headers_map.get(pid, f"PCD {idx + 1}")
        spec_row = str(spec_ecd_map.get(str(pid), "") or "").strip()
        if not spec_row:
            spec_row = master_spec_ecd
        pcd_columns.append(
            {
                "id": pid,
                "label": label,
                "ecd": ecd_map.get(pid, ""),
                "spec_ecd": spec_row,
            }
        )

    depth_rows = []
    for row in depth_rows_raw:
        row_pcd_values = row.get("pcd_values", {})
        if not row_pcd_values:
            row_pcd_values = {pcd_ids[0]: row.get("pcd", "")}

        pcd_list = [row_pcd_values.get(pid, "") for pid in pcd_ids]
        pcd_cells = [
            {
                "id": pid,
                "value": row_pcd_values.get(pid, ""),
            }
            for pid in pcd_ids
        ]
        depth_rows.append(
            {
                "depth": row.get("depth", ""),
                "depth_slug": _depth_slug(row.get("depth", "")),
                "pcd_list": pcd_list,
                "pcd_cells": pcd_cells,
                "surface": row.get("surface", ""),
                "core": row.get("core", ""),
            }
        )

    depth_labels = [row.get("depth") for row in depth_rows]
    pcd_values = [row.get("pcd_list", [""])[0] for row in depth_rows]
    # One merged blank cell under Surface/Core for depths beyond row 5 (no inner horizontal rules).
    hardness_blank_rowspan = max(len(depth_rows) - 5, 0)

    return {
        "obs_data": obs_data,
        "depth_rows": depth_rows,
        "depth_labels": depth_labels,
        "pcd_values": pcd_values,
        "pcd_headers": pcd_headers,
        "pcd_ids": pcd_ids,
        "pcd_columns": pcd_columns,
        "primary_pcd_id": primary_pcd_id,
        "ecd_map": ecd_map,
        "spec_ecd_map": spec_ecd_map,
        "master_spec_ecd": master_spec_ecd,
        "hardness_blank_rowspan": hardness_blank_rowspan,
    }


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
            existing_obs = report.observation_table or {}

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

            # Full form submission — prefer full observation JSON (same as operator save)
            report.surface_hardness = request.POST.get("obs_surface", "").strip()
            report.core_hardness = request.POST.get("obs_core", "").strip()
            report.effective_case_depth = request.POST.get("obs_depth", "").strip()

            report.case_micro = request.POST.get("case_micro", "").strip()
            report.core_micro = request.POST.get("core_micro", "").strip()
            report.gbo = (
                request.POST.get("gbo_micro") or request.POST.get("gbo", "") or ""
            ).strip()

            report.disposition = request.POST.get("disposition", "In Progress").strip()
            report.remarks = request.POST.get("remarks", "").strip()

            cov = request.POST.get("cut_off_value")
            if cov not in (None, ""):
                try:
                    report.cut_off_value = float(cov)
                except ValueError:
                    pass

            # Uploaded images
            if "micro_photo_case" in request.FILES:
                report.micro_photo_case = request.FILES["micro_photo_case"]
            if "micro_photo_core" in request.FILES:
                report.micro_photo_core = request.FILES["micro_photo_core"]
            if "micro_other" in request.FILES:
                report.micro_other = request.FILES["micro_other"]
            if "micro_nmtp" in request.FILES:
                report.micro_nmtp = request.FILES["micro_nmtp"]

            parsed_hidden = {}
            raw_ot = request.POST.get("observation_table", "").strip()
            if raw_ot:
                try:
                    parsed_hidden = json.loads(raw_ot)
                    if not isinstance(parsed_hidden, dict):
                        parsed_hidden = {}
                except json.JSONDecodeError:
                    parsed_hidden = {}

            if parsed_hidden:
                merged_obs = {**(existing_obs or {}), **parsed_hidden}
                summary_block = parsed_hidden.get("summary") or {}
                merged_obs["case_micro"] = summary_block.get(
                    "case_micro",
                    merged_obs.get("case_micro", report.case_micro),
                )
                merged_obs["core_micro"] = summary_block.get(
                    "core_micro",
                    merged_obs.get("core_micro", report.core_micro),
                )
                merged_obs["gbo"] = summary_block.get(
                    "gbo",
                    merged_obs.get("gbo", report.gbo),
                )
                merged_obs["carbide"] = summary_block.get(
                    "carbide",
                    merged_obs.get(
                        "carbide",
                        request.POST.get("obs_carbide", "").strip(),
                    ),
                )
                report.observation_table = merged_obs
                if summary_block.get("surface"):
                    report.surface_hardness = str(summary_block["surface"]).strip()
                if summary_block.get("core"):
                    report.core_hardness = str(summary_block["core"]).strip()
                if summary_block.get("depth"):
                    report.effective_case_depth = str(summary_block["depth"]).strip()
                report.case_micro = merged_obs.get("case_micro", report.case_micro)
                report.core_micro = merged_obs.get("core_micro", report.core_micro)
                report.gbo = merged_obs.get("gbo", report.gbo)
            else:
                # Fallback: indexed POST fields (no JS payload)
                depth_values = []
                pcd_ids = [str(pid) for pid in (existing_obs.get("pcd_ids") or [])]

                if not pcd_ids:
                    discovered_ids = set()

                    for key in request.POST.keys():
                        m = re.match(r"^pcd_[^_]+_(\d+)$", key)
                        if m:
                            discovered_ids.add(m.group(1))

                    pcd_ids = sorted(discovered_ids, key=int) or ["1"]
                pcd_headers_map = existing_obs.get("pcd_headers", {}) or {}
                pcd_headers_map = {
                    str(pid): pcd_headers_map.get(str(pid), f"PCD {idx + 1}")
                    for idx, pid in enumerate(pcd_ids)
                }

                index = 0
                while True:
                    depth = request.POST.get(f"depth_{index}")
                    if depth is None:
                        break

                    pcd_values = {}
                    for pcd_id in pcd_ids:
                        val = request.POST.get(f"pcd_{index}_{pcd_id}", "")
                        pcd_values[pcd_id] = val.strip() if isinstance(val, str) else ""

                    if len(pcd_ids) == 1 and not pcd_values.get(pcd_ids[0]):
                        pcd_values[pcd_ids[0]] = request.POST.get(
                            f"pcd_{index}", ""
                        ).strip()

                    surface = request.POST.get(f"surface_{index}")
                    core = request.POST.get(f"core_{index}")
                    depth_values.append(
                        {
                            "depth": depth.strip(),
                            "pcd": pcd_values.get(pcd_ids[0], ""),
                            "pcd_values": pcd_values,
                            "surface": (surface or "").strip(),
                            "core": (core or "").strip(),
                        }
                    )
                    index += 1

                ecd_fallback = {}
                for pid in pcd_ids:
                    ecd_fallback[pid] = request.POST.get(
                        f"effective_case_depth_{pid}", ""
                    ).strip()

                report.observation_table = {
                    **(existing_obs or {}),
                    "pcd_ids": pcd_ids,
                    "pcd_headers": pcd_headers_map,
                    "depth_values": depth_values,
                    "effective_case_depth": ecd_fallback,
                    "case_micro": report.case_micro,
                    "core_micro": report.core_micro,
                    "gbo": report.gbo,
                    "carbide": request.POST.get("obs_carbide", "").strip(),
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
                try:
                    notify_metallurgy_report_pending(
                        ticket, report, report.submitted_by
                    )
                except Exception as mail_exc:
                    print("Metallurgy pending notification:", mail_exc)
                messages.success(
                    request,
                    "Report updated successfully.",
                )
                return redirect(
                    "view_metallurgy_report",
                    report_register_no=report_register_no,
                )
            except Exception as e:
                print("Save failed:", e)
                CreateLog(
                    request,
                    "2",
                    f"Failed to save metallurgy report for ticket {report_register_no}: {str(e)}",
                )
                messages.error(
                    request,
                    "Failed to update report. Please try again.",
                )
                return redirect(
                    "view_metallurgy_report",
                    report_register_no=report_register_no,
                )

        # GET mode
        ticket = _ticket_master_fallback(ticket)
        obs_ctx = _build_observation_context(report)
        obs_data = obs_ctx["obs_data"]

        approval_users = approval_users_qs_for_ticket(ticket)

        return render(
            request,
            "metallurgy/view_report.html",
            {
                "report": report,
                "ticket": ticket,
                "depth_rows": obs_ctx["depth_rows"],
                "depth_labels": obs_ctx["depth_labels"],
                "pcd_values": obs_ctx["pcd_values"],
                "pcd_headers": obs_ctx["pcd_headers"],
                "pcd_ids": obs_ctx["pcd_ids"],
                "pcd_columns": obs_ctx["pcd_columns"],
                "primary_pcd_id": obs_ctx["primary_pcd_id"],
                "ecd_map": obs_ctx["ecd_map"],
                "spec_ecd_map": obs_ctx["spec_ecd_map"],
                "master_spec_ecd": obs_ctx["master_spec_ecd"],
                "hardness_blank_rowspan": obs_ctx["hardness_blank_rowspan"],
                "observation_snapshot": obs_data,
                "case_micro": obs_data.get("case_micro", "-"),
                "core_micro": obs_data.get("core_micro", "-"),
                "gbo": obs_data.get("gbo", "-"),
                "carbide": obs_data.get("carbide", "-"),
                "instrument_table": report.instruments_used or [],
                "approval_users": approval_users,
                "instrument_choices": [
                    "Rockwell Hardness Tester-Saroj-Twin",
                    "Digital Rockwell Hardness Tester",
                    "Microscope-Leica-DM2700M",
                    "Vickers Hardness Tester",
                    "Micro Vickers Hardness Tester-HT-106",
                    "Auto Micro Vickers Hardness Tester-HT-163",
                ],
                "user_role": user_role,
                "metallurgy_ajax_urls": {
                    "verify": reverse(
                        "verify_ticket", args=[ticket.report_register_no]
                    ),
                    "approve": reverse(
                        "approve_ticket", args=[ticket.report_register_no]
                    ),
                },
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


@login_required
def verify_ticket(request, report_register_no):
    """AJAX: Verify a metallurgy ticket and update its status."""
    if request.method == "POST":
        print(request.body)
        ticket = get_object_or_404(
            MetallurgyTicket, report_register_no=report_register_no
        )
        report = getattr(ticket, "report", None)
        payload = {}
        try:
            payload = json.loads(request.body.decode("utf-8")) if request.body else {}
        except json.JSONDecodeError:
            payload = {}

        approval_user_id = payload.get("approval_user_id")
        if not approval_user_id:
            return JsonResponse(
                {"status": "error", "message": "Select a user to verify."},
                status=400,
            )
        met_apr_usr = (
            approval_users_qs_for_ticket(ticket).filter(id=approval_user_id).first()
        )
        if not met_apr_usr:
            return JsonResponse(
                {
                    "status": "error",
                    "message": "Invalid approval user for this plant.",
                },
                status=400,
            )

        verified_by = met_apr_usr.employee_no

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
        payload = {}
        try:
            payload = json.loads(request.body.decode("utf-8")) if request.body else {}
        except json.JSONDecodeError:
            payload = {}

        approval_user_id = payload.get("approval_user_id")
        if not approval_user_id:
            return JsonResponse(
                {"status": "error", "message": "Select a user to approve."},
                status=400,
            )
        met_apr_usr = (
            approval_users_qs_for_ticket(ticket).filter(id=approval_user_id).first()
        )
        if not met_apr_usr:
            return JsonResponse(
                {
                    "status": "error",
                    "message": "Invalid approval user for this plant.",
                },
                status=400,
            )

        approved_by = met_apr_usr.employee_no

        # Update ticket
        ticket.approved_by = approved_by
        ticket.save(update_fields=["approved_by"])

        # Update linked report
        if report:
            report.approved_by = approved_by
            report.save(update_fields=["approved_by"])

        try:
            notify_metallurgy_report_approved(ticket, report, approved_by)
        except Exception as mail_exc:
            print("Metallurgy approved notification:", mail_exc)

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


@login_required
def export_metallurgy_excel(request, report_register_no):
    """Export metallurgy report to Excel file."""
    report = get_object_or_404(
        MetallurgyReport, ticket__report_register_no=report_register_no
    )

    observation_data = report.observation_table or {}
    depth_rows = observation_data.get("depth_values", [])
    traverse_values = report.traverse_values or {}
    instruments_used = report.instruments_used or []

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

    # Set column widths
    ws.column_dimensions["A"].width = 25
    ws.column_dimensions["B"].width = 15
    ws.column_dimensions["C"].width = 15
    ws.column_dimensions["D"].width = 15
    ws.column_dimensions["E"].width = 15
    ws.column_dimensions["F"].width = 15
    ws.column_dimensions["G"].width = 15
    ws.column_dimensions["H"].width = 15

    # HEADER
    ws.merge_cells("A1:H1")
    ws["A1"] = "L.G. BALAKRISHNAN & BROS LTD"
    ws["A1"].font = openpyxl_styles.Font(bold=True, size=14)
    ws.merge_cells("A2:H2")
    ws["A2"] = "METALLURGICAL REPORT"
    ws["A2"].font = openpyxl_styles.Font(bold=True, size=12)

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
            f"Part Number: {report.ticket.part_number or '-'}",
            f"Process: {report.ticket.process or '-'}",
            f"HT Date: {report.ticket.date}",
        ]
    )
    ws.append(
        [
            f"Part Name: {report.ticket.part_name or '-'}",
            f"Sampling Qty: {report.ticket.sampling_qty or '-'}",
            f"IOM Ref No: {report.ticket.reference_no or '-'}",
        ]
    )
    ws.append(
        [
            f"Shift: {report.ticket.shift or '-'}",
            f"Material Grade: {report.ticket.material_grade or '-'}",
            f"Customer: {report.ticket.customer_name or '-'}",
        ]
    )

    row = ws.max_row + 2

    # SUMMARY TABLE HEADER
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=8)
    ws.cell(row=row, column=1).value = "SUMMARY OF REPORT"
    ws.cell(row=row, column=1).font = openpyxl_styles.Font(bold=True)
    ws.cell(row=row, column=1).fill = openpyxl_styles.PatternFill(
        start_color="D3D3D3", fill_type="solid"
    )
    row += 1

    summary_headers = [
        "PARAMETER",
        "Surface Hardness",
        "Core Hardness",
        "Effective Case Depth",
        "CASE MICRO",
        "CORE MICRO",
        "GBO",
        "CARBIDE",
    ]
    ws.append(summary_headers)
    for cell in ws[row]:
        cell.font = openpyxl_styles.Font(bold=True)
        cell.fill = openpyxl_styles.PatternFill(start_color="F0F0F0", fill_type="solid")
    row += 1

    # SPECIFICATION from ticket
    spec_surface = f"{report.ticket.spec_surface_min or ''} - {report.ticket.spec_surface_max or ''} ({report.ticket.spec_surface_scale or ''})".strip()
    spec_core = f"{report.ticket.spec_core_min or ''} - {report.ticket.spec_core_max or ''} ({report.ticket.spec_core_scale or ''})".strip()
    spec_ecd = f"{report.ticket.spec_casedepth_min or ''} - {report.ticket.spec_casedepth_max or ''} ({report.ticket.spec_casedepth_scale or ''})".strip()

    ws.append(
        [
            "SPECIFICATION",
            spec_surface if spec_surface else "-",
            spec_core if spec_core else "-",
            spec_ecd if spec_ecd else "-",
            report.ticket.case_micro_spec or "-",
            report.ticket.core_micro_spec or "-",
            report.ticket.spec_gbo or "-",
            report.ticket.spec_carbide or "-",
        ]
    )
    row += 1

    # OBSERVATION values
    ws.append(
        [
            "OBSERVATION",
            report.surface_hardness or "-",
            report.core_hardness or "-",
            report.effective_case_depth or "-",
            report.case_micro or "-",
            report.core_micro or "-",
            report.gbo or "-",
            "",
        ]
    )

    row = ws.max_row + 2

    # OBSERVATION TABLE HEADER
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=6)
    ws.cell(row=row, column=1).value = "OBSERVATION"
    ws.cell(row=row, column=1).font = openpyxl_styles.Font(bold=True)
    ws.cell(row=row, column=1).fill = openpyxl_styles.PatternFill(
        start_color="D3D3D3", fill_type="solid"
    )
    row += 1

    ws.append(["CASE DEPTH (mm)", "PCD", "S1", "S2", "R1", "R2"])
    for cell in ws[row]:
        cell.font = openpyxl_styles.Font(bold=True)
        cell.fill = openpyxl_styles.PatternFill(start_color="F0F0F0", fill_type="solid")
    row += 1

    # Add observation rows
    for idx, r in enumerate(depth_rows, 1):
        s_val = traverse_values.get(f"s{idx}", "")
        r_val = traverse_values.get(f"r{idx}", "")
        ws.append(
            [
                r.get("depth", ""),
                r.get("pcd", ""),
                s_val,
                "",
                r_val,
                "",
            ]
        )

    # Effective Case Depth row
    ws.append(
        [
            "Effective Case Depth (mm)",
            report.effective_case_depth or "-",
            "",
            "",
            "",
            "",
        ]
    )

    row = ws.max_row + 2

    # MICROSTRUCTURE OBSERVATION
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=3)
    ws.cell(row=row, column=1).value = "MICROSTRUCTURE OBSERVATION"
    ws.cell(row=row, column=1).font = openpyxl_styles.Font(bold=True)
    ws.cell(row=row, column=1).fill = openpyxl_styles.PatternFill(
        start_color="D3D3D3", fill_type="solid"
    )
    row += 1
    ws.append(["Disposition", report.disposition or "-"])
    ws.append(["Remarks", report.remarks or "-"])

    row = ws.max_row + 2

    # INSTRUMENTS USED
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=3)
    ws.cell(row=row, column=1).value = "INSTRUMENTS USED FOR METALLURGICAL INSPECTION"
    ws.cell(row=row, column=1).font = openpyxl_styles.Font(bold=True)
    ws.cell(row=row, column=1).fill = openpyxl_styles.PatternFill(
        start_color="D3D3D3", fill_type="solid"
    )
    row += 1
    ws.append([", ".join(instruments_used) if instruments_used else "-"])

    row = ws.max_row + 2

    # SIGNATURE SECTION
    ws.append(
        [
            "Checked By",
            report.checked_by or "-",
            "Verified By",
            report.verified_by or "-",
            "Approved By",
            report.approved_by or "-",
        ]
    )

    # Add chart image at bottom
    if chart_image_data:
        try:
            chart_img = PILImage.open(BytesIO(chart_image_data))
            chart_path = BytesIO()
            chart_img.save(chart_path, format="PNG")
            chart_path.seek(0)
            excel_img = XLImage(chart_path)
            ws.add_image(excel_img, f"A{ws.max_row + 3}")
        except Exception:
            pass

    # Save workbook to BytesIO first
    output = BytesIO()
    wb.save(output)
    output.seek(0)

    # Response
    response = HttpResponse(
        output.read(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = (
        f'attachment; filename="Metallurgy_Report_{report_register_no}.xlsx"'
    )
    return response
