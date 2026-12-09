"""Django views for metallurgy ticket and report management."""

import json
import re

from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render
from django.utils import timezone

from Accounts.models import Employee

from ...models.extra import AssetLogs
from ...models.metallurgy import MetallurgyReport, MetallurgyTicket
from .met_extras import (
    build_filter,
    employee_can_approve_metallurgy,
    employee_can_verify_metallurgy,
    employee_is_metallurgy_admin,
    get_report_workflow,
    get_scope,
)


@login_required(login_url="signin")
def metallurgy_dashboard(request):
    """Render the metallurgy dashboard view for authorized users."""

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    is_admin = employee_is_metallurgy_admin(employee)
    if user_role in [
        "1",
        "2",
        "3a",
        "3b",
        "3c",
        "4a",
        "4b",
        "4c",
        "5a",
        "5b",
        "6",
    ] or is_admin:
        if is_admin:
            plant_filter = {}
        else:
            plant_obj, plant_code, division_obj = get_scope(
                request, employee, user_role
            )
            if not plant_obj:
                return redirect("select_plant")
            plant_filter = build_filter(plant_obj, plant_code, division_obj)

        tickets = MetallurgyTicket.objects.filter(**plant_filter).order_by("-date")
        reports = (
            MetallurgyReport.objects.filter(**plant_filter)
            .select_related("ticket")
            .order_by("-inspected_date")
        )

        start_date = request.GET.get("start_date")
        end_date = request.GET.get("end_date")
        if start_date:
            reports = reports.filter(inspected_date__gte=start_date)
            tickets = tickets.filter(date__gte=start_date)
        if end_date:
            reports = reports.filter(inspected_date__lte=end_date)
            tickets = tickets.filter(date__lte=end_date)

        total_reports = reports.count()
        solved_tickets = reports.count()

        pending_tickets_count = (
            tickets.filter(status__in=["created", "received"])
            .exclude(pk__in=reports.values_list("ticket_id", flat=True))
            .count()
        )

        report_workflows = {
            report.pk: get_report_workflow(report) for report in reports
        }
        pending_for_verified = sum(
            1
            for report in reports
            if report_workflows[report.pk]["status"] in {"SUBMITTED", "RESUBMITTED"}
        )
        pending_for_approval = sum(
            1
            for report in reports
            if report_workflows[report.pk]["status"] == "VERIFIED"
        )
        verified_reports_count = sum(
            1
            for report in reports
            if report_workflows[report.pk]["status"] in {"VERIFIED", "APPROVED"}
        )
        approved_reports_count = sum(
            1
            for report in reports
            if report_workflows[report.pk]["status"] == "APPROVED"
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

        inspected_by_keys = []
        for checked_by in (
            reports.filter(inspected_date__isnull=False)
            .values_list("checked_by", flat=True)
            .distinct()
        ):
            normalized = checked_by or ""
            if normalized not in inspected_by_keys:
                inspected_by_keys.append(normalized)

        inspected_by_series = []
        for checked_by in inspected_by_keys:
            label = checked_by or "Pending"
            series_data = [
                reports.filter(inspected_date=d, checked_by=checked_by).count()
                for d in dates_qs
            ]
            inspected_by_series.append({"name": label, "data": series_data})

        def parse_float(val):
            if not val:
                return None
            try:
                return float(val)
            except (ValueError, TypeError):
                pass
            try:
                cleaned = str(val).replace(",", "")
                match = re.search(r"[-+]?[0-9]*\.?[0-9]+", cleaned)
                if match:
                    return float(match.group())
            except (ValueError, TypeError):
                pass
            return None

        def parse_hardness_avg(val):
            if not val:
                return None
            cleaned = str(val).strip()
            if "-" in cleaned:
                parts = cleaned.split("-")
                nums = []
                for p in parts:
                    n = parse_float(p)
                    if n is not None:
                        nums.append(n)
                if nums:
                    return sum(nums) / len(nums)
            return parse_float(cleaned)

        part_trend_data = {}
        all_traverse_keys = set()
        for r in reports.order_by("inspected_date"):
            part_no = r.ticket.part_number if r.ticket else None
            if not part_no:
                continue
            report_no = r.ticket.report_register_no if r.ticket else ""
            if part_no not in part_trend_data:
                part_trend_data[part_no] = {
                    "batch_numbers": [],
                    "reports": [],
                    "surface_hardness": [],
                    "surface_hardness_str": [],
                    "core_hardness": [],
                    "core_hardness_str": [],
                    "ecd": [],
                    "traverse": [],
                    "process_readings": [],
                }
            batch_number = (
                (r.ticket.batch_number or "").strip() if r.ticket else ""
            )
            process_name = (r.ticket.process or "") if r.ticket else ""
            reading_metadata = [
                (
                    "Surface Hardness",
                    r.surface_hardness,
                    r.ticket.spec_surface_scale if r.ticket else "",
                ),
                (
                    "Core Hardness",
                    r.core_hardness,
                    r.ticket.spec_core_scale if r.ticket else "",
                ),
                (
                    "Effective Case Depth",
                    r.effective_case_depth,
                    r.ticket.spec_casedepth_scale if r.ticket else "",
                ),
            ]
            for parameter, value, unit in reading_metadata:
                if value is not None and str(value).strip():
                    part_trend_data[part_no]["process_readings"].append(
                        {
                            "batch_number": batch_number,
                            "part_number": part_no,
                            "report_number": report_no,
                            "process_name": process_name,
                            "process_parameter": parameter,
                            "recorded_value": value,
                            "unit": unit or "",
                        }
                    )
            traverse = {}
            if isinstance(r.traverse_values, dict):
                traverse = {
                    k: parse_hardness_avg(v) for k, v in r.traverse_values.items()
                }
                all_traverse_keys.update(traverse.keys())
            part_trend_data[part_no]["batch_numbers"].append(batch_number)
            part_trend_data[part_no]["reports"].append(report_no)
            part_trend_data[part_no]["surface_hardness_str"].append(
                r.surface_hardness or ""
            )
            part_trend_data[part_no]["surface_hardness"].append(
                parse_hardness_avg(r.surface_hardness)
            )
            part_trend_data[part_no]["core_hardness_str"].append(r.core_hardness or "")
            part_trend_data[part_no]["core_hardness"].append(
                parse_hardness_avg(r.core_hardness)
            )
            part_trend_data[part_no]["ecd"].append(parse_float(r.effective_case_depth))
            part_trend_data[part_no]["traverse"].append(traverse)

        for part_no, data in part_trend_data.items():
            for key in sorted(all_traverse_keys):
                data[key] = [t.get(key) for t in data["traverse"]]
            del data["traverse"]

        reports_data = []
        for r in reports:
            reports_data.append(
                {
                    "inspected_date": (
                        r.inspected_date.strftime("%Y-%m-%d")
                        if r.inspected_date
                        else ""
                    ),
                    "report_register_no": (
                        r.ticket.report_register_no if r.ticket else ""
                    ),
                    "ticket_created_by": (
                        r.ticket.ticket_created_by if r.ticket else ""
                    ),
                    "part_number": r.ticket.part_number if r.ticket else "",
                    "part_name": r.ticket.part_name if r.ticket else "",
                    "reference_no": r.ticket.reference_no if r.ticket else "",
                    "process": r.ticket.process if r.ticket else "",
                    "batch_number": r.ticket.batch_number if r.ticket else "",
                    "checked_by": r.checked_by or "Pending",
                    "verified_by": r.verified_by or "Pending",
                    "approved_by": r.approved_by or "Pending",
                    "status": report_workflows.get(r.pk, {}).get(
                        "status", "SUBMITTED"
                    ),
                    "rejection_reason": report_workflows.get(r.pk, {}).get(
                        "latest_rejection_reason", ""
                    ),
                    "report_url": (
                        f"/metallurgy/report/{r.ticket.report_register_no}/"
                        if r.ticket and r.ticket.report_register_no
                        else ""
                    ),
                }
            )

        context = {
            "reports": reports,
            "reports_data": json.dumps(reports_data),
            "total_reports": total_reports,
            "total_tickets": total_tickets,
            "created_count": created_count,
            "received_count": received_count,
            "solved_tickets": solved_tickets,
            "pending_tickets_count": pending_tickets_count,
            "pending_for_verified": pending_for_verified,
            "pending_for_approval": pending_for_approval,
            "verified_reports_count": verified_reports_count,
            "approved_reports_count": approved_reports_count,
            "new_this_week": new_this_week,
            "dates_json": json.dumps(dates),
            "counts_json": json.dumps(report_counts_by_date),
            "inspected_by_dates_json": json.dumps(dates),
            "inspected_by_series_json": json.dumps(inspected_by_series),
            "part_trend_data": json.dumps(part_trend_data),
            "part_numbers": json.dumps(sorted(part_trend_data.keys())),
        }

        return render(request, "metallurgy/metallurgy_dashboard.html", context)

    AssetLogs.log(request, "2", "Unauthorized access to metallurgy_dashboard")
    logout(request)
    return redirect("signin")


@login_required(login_url="signin")
def inspector_dashboard(request):
    """View verified metallurgy reports with linked ticket details for inspectors."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    is_admin = employee_is_metallurgy_admin(employee)
    can_verify = employee_can_verify_metallurgy(employee)
    can_approve = employee_can_approve_metallurgy(employee)
    if not (is_admin or can_verify or can_approve):
        return HttpResponseForbidden(
            "Only Verifiers, Approvers, and Admins can access report queues."
        )

    if is_admin or can_verify or can_approve:
        if is_admin:
            plant_filter = {}
        else:
            plant_obj, plant_code, division_obj = get_scope(
                request, employee, user_role
            )
            if not plant_obj:
                return redirect("select_plant")
            plant_filter = build_filter(plant_obj, plant_code, division_obj)
        reports = (
            MetallurgyReport.objects.select_related("ticket")
            .filter(**plant_filter, ticket__status="solved")
            .order_by("-ticket__id")
        )

        verifier_data = []
        approver_data = []
        verifier_idx = 1
        approver_idx = 1
        for r in reports:
            item = {
                "id": 0,
                "submitted_at": (
                    r.submitted_at.strftime("%Y-%m-%d %H:%M") if r.submitted_at else ""
                ),
                "report_register_no": (r.ticket.report_register_no if r.ticket else ""),
                "received_from": r.ticket.received_from if r.ticket else "",
                "part_number": r.ticket.part_number if r.ticket else "",
                "part_name": r.ticket.part_name if r.ticket else "",
                "process": r.ticket.process if r.ticket else "",
                "checked_by": r.checked_by or "",
                "verified_by": r.verified_by or "",
                "approved_by": r.approved_by or "",
                "status": get_report_workflow(r)["status"],
                "report_url": (
                    f"/metallurgy/report/{r.ticket.report_register_no}/"
                    if r.ticket and r.ticket.report_register_no
                    else ""
                ),
            }
            workflow_status = get_report_workflow(r)["status"]
            if (is_admin or can_verify) and workflow_status in {
                "SUBMITTED",
                "RESUBMITTED",
            }:
                item["status"] = workflow_status
                item["id"] = verifier_idx
                verifier_idx += 1
                verifier_data.append(item)
            elif (is_admin or can_approve) and workflow_status in {
                "VERIFIED",
                "APPROVED",
            }:
                item["id"] = approver_idx
                approver_idx += 1
                approver_data.append(item)

        return render(
            request,
            "metallurgy_operator/metallury_inspector.html",
            {
                "reports": reports,
                "verifier_data": verifier_data,
                "approver_data": approver_data,
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to inspector_dashboard")
    logout(request)
    return redirect("signin")





import json
import re
from io import BytesIO

from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_POST

from openpyxl import Workbook


@require_POST
def export_metallurgy_trend_excel(request):
    try:
        selected_part = request.POST.get("selectedPart", "").strip()
        data = json.loads(request.POST.get("data", "{}"))

        if not selected_part:
            return JsonResponse(
                {"error": "Part Number is required"},
                status=400
            )

        batch_numbers = data.get("batch_numbers", [])
        surface_values = data.get("surface_hardness", [])
        core_values = data.get("core_hardness", [])
        ecd_values = data.get("ecd", [])

        workbook = Workbook()

        # Sheet 1: Surface Hardness
        surface_sheet = workbook.active
        surface_sheet.title = "Surface Hardness"
        surface_sheet.append(["Batch No", "Surface Hardness"])

        for index, batch_number in enumerate(batch_numbers):
            surface_sheet.append([
                batch_number or "",
                surface_values[index]
                if index < len(surface_values)
                and surface_values[index] is not None
                else ""
            ])

        # Sheet 2: Core Hardness
        core_sheet = workbook.create_sheet("Core Hardness")
        core_sheet.append(["Batch No", "Core Hardness"])

        for index, batch_number in enumerate(batch_numbers):
            core_sheet.append([
                batch_number or "",
                core_values[index]
                if index < len(core_values)
                and core_values[index] is not None
                else ""
            ])

        # Sheet 3: ECD
        ecd_sheet = workbook.create_sheet("ECD")
        ecd_sheet.append(["Batch No", "ECD"])

        for index, batch_number in enumerate(batch_numbers):
            ecd_sheet.append([
                batch_number or "",
                ecd_values[index]
                if index < len(ecd_values)
                and ecd_values[index] is not None
                else ""
            ])

        # Prepare Excel file in memory
        excel_file = BytesIO()
        workbook.save(excel_file)
        excel_file.seek(0)

        filename_part = re.sub(
            r"[^\w.-]+",
            "_",
            selected_part
        )

        response = HttpResponse(
            excel_file.getvalue(),
            content_type=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            )
        )

        response["Content-Disposition"] = (
            f'attachment; filename="Metallurgy_Trend_{filename_part}.xlsx"'
        )

        return response

    except Exception as exc:
        return JsonResponse(
            {"error": str(exc)},
            status=500
        )
