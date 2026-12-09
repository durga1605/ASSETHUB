"""Listing of rejected metallurgy reports for Operators and Admins."""

from datetime import datetime
from io import BytesIO

from django.contrib.auth.decorators import login_required
from django.http import (
    HttpResponse,
    HttpResponseBadRequest,
    HttpResponseForbidden,
    HttpResponseNotAllowed,
)
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from Accounts.models import Employee

from ...models.metallurgy import MetallurgyReport
from .met_extras import (
    build_filter,
    employee_can_operate_metallurgy,
    employee_is_metallurgy_admin,
    get_report_workflow,
    get_scope,
)

EXPORT_HEADERS = (
    "Report No",
    "Batch No",
    "Part No",
    "Part Name",
    "Rejected By",
    "Rejected At",
    "Rejection Remarks",
)


def _format_rejected_at(value):
    parsed = None
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str):
        parsed = parse_datetime(value)

    if parsed is None:
        display_value = str(value or "-")
        return display_value, display_value

    if timezone.is_aware(parsed):
        parsed = timezone.localtime(parsed)
    excel_value = parsed.replace(tzinfo=None)
    return parsed.strftime("%d %b %Y, %I:%M %p"), excel_value


def _load_rejected_reports(request):
    """Load reports using the existing Operator/Admin access boundaries."""
    employee = Employee.objects.get(employee_code=request.user)
    is_admin = employee_is_metallurgy_admin(employee)
    if not (is_admin or employee_can_operate_metallurgy(employee)):
        return None, HttpResponseForbidden(
            "Only Metallurgy Operators or Admins can access rejected reports."
        )

    report_filters = {}
    if not is_admin:
        user_role = employee.role.role_id
        plant_obj, plant_code, division_obj = get_scope(
            request, employee, user_role
        )
        if not plant_obj:
            return None, redirect("select_plant")
        report_filters = {
            **build_filter(plant_obj, plant_code, division_obj),
            "submitted_by": request.user.username,
        }

    reports = (
        MetallurgyReport.objects.select_related("ticket")
        .filter(**report_filters)
        .order_by("-submitted_at")
    )

    rejected_reports = []
    for report in reports:
        workflow = get_report_workflow(report)
        if workflow["status"] != "REJECTED":
            continue

        rejection_event = next(
            (
                event
                for event in reversed(workflow["history"])
                if isinstance(event, dict) and event.get("event") == "rejected"
            ),
            {},
        )
        report.rejection_reason = (
            workflow.get("latest_rejection_reason")
            or rejection_event.get("reason")
            or rejection_event.get("details")
            or ""
        )
        report.rejected_by = rejection_event.get("by", "")
        report.rejected_by_role = rejection_event.get("rejected_by_role", "")
        report.rejected_at_display, report.rejected_at_excel = (
            _format_rejected_at(rejection_event.get("at", ""))
        )
        rejected_reports.append(report)

    return {
        "rejected_reports": rejected_reports,
        "is_metallurgy_admin": is_admin,
    }, None


@login_required(login_url="signin")
def metallurgy_operator_rejected_reports(request):
    """List rejected reports for Operators or all reports for Admins."""
    context, response = _load_rejected_reports(request)
    if response:
        return response

    return render(
        request,
        "metallurgy_operator/rejected_reports.html",
        context,
    )


def _report_export_values(report):
    """Return user-visible report values, excluding page action controls."""
    rejected_by = report.rejected_by or "-"
    if report.rejected_by_role:
        rejected_by = f"{rejected_by} ({report.rejected_by_role.title()})"

    return (
        report.ticket.report_register_no or "-",
        report.ticket.batch_number or "-",
        report.ticket.part_number or "-",
        report.ticket.part_name or "-",
        rejected_by,
        report.rejected_at_excel,
        report.rejection_reason or "-",
    )


def _report_image_values(report):
    values = list(_report_export_values(report))
    values[5] = report.rejected_at_display
    return values


def _excel_export_response(reports):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Rejected Reports"
    worksheet.append(EXPORT_HEADERS)

    for report in reports:
        worksheet.append(_report_export_values(report))

    header_fill = PatternFill(fill_type="solid", fgColor="24476B")
    for cell in worksheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(vertical="center", wrap_text=True)

    column_widths = (22, 18, 18, 28, 27, 24, 70)
    for index, width in enumerate(column_widths, start=1):
        worksheet.column_dimensions[get_column_letter(index)].width = width

    for row in worksheet.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            if isinstance(cell.value, str):
                cell.data_type = "s"
        timestamp_cell = row[5]
        if isinstance(timestamp_cell.value, datetime):
            timestamp_cell.number_format = "dd mmm yyyy, hh:mm AM/PM"

    worksheet.freeze_panes = "A2"
    worksheet.auto_filter.ref = worksheet.dimensions

    output = BytesIO()
    workbook.save(output)
    response = HttpResponse(
        output.getvalue(),
        content_type=(
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ),
    )
    response["Content-Disposition"] = (
        'attachment; filename="metallurgy-rejected-reports.xlsx"'
    )
    return response


def _image_export_response(reports, export_format):
    from PIL import Image, ImageDraw, ImageFont

    column_widths = (210, 145, 145, 220, 220, 210, 520)
    padding = 12
    table_width = sum(column_widths)
    regular_font = ImageFont.load_default(size=17)
    title_font = ImageFont.load_default(size=24)
    header_font = ImageFont.load_default(size=17)
    probe = Image.new("RGB", (1, 1))
    probe_draw = ImageDraw.Draw(probe)

    def wrap_text(value, font, max_width):
        words = str(value).split() or ["-"]
        lines = []
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if probe_draw.textlength(candidate, font=font) <= max_width:
                current = candidate
                continue
            if current:
                lines.append(current)
                current = ""
            for character in word:
                candidate = f"{current}{character}"
                if (
                    current
                    and probe_draw.textlength(candidate, font=font) > max_width
                ):
                    lines.append(current)
                    current = character
                else:
                    current = candidate
        if current:
            lines.append(current)
        return lines

    export_rows = [EXPORT_HEADERS]
    export_rows.extend(
        tuple(str(value or "-") for value in _report_image_values(report))
        for report in reports
    )
    line_height = regular_font.getbbox("Ag")[3] + 5
    wrapped_rows = []
    for row in export_rows:
        wrapped_rows.append(
            [
                wrap_text(value, header_font if not wrapped_rows else regular_font,
                          width - 2 * padding)
                for value, width in zip(row, column_widths)
            ]
        )

    title_height = title_font.getbbox("Ag")[3]
    header_height = max(
        max(len(lines) for lines in wrapped_rows[0]) * line_height
        + 2 * padding,
        42,
    )
    row_heights = [
        max(max(len(lines) for lines in row) * line_height + 2 * padding, 42)
        for row in wrapped_rows[1:]
    ]
    image_height = (
        24 + title_height + 12 + regular_font.getbbox("Ag")[3] + 18
        + header_height + sum(row_heights)
    )
    image = Image.new("RGB", (table_width, image_height), "white")
    draw = ImageDraw.Draw(image)
    generated_at = timezone.localtime().strftime("%d %b %Y, %I:%M %p")
    draw.text((padding, 20), "Metallurgy Rejected Reports", font=title_font, fill="#212529")
    draw.text(
        (padding, 20 + title_height + 8),
        f"Generated: {generated_at}",
        font=regular_font,
        fill="#495057",
    )

    y = 20 + title_height + 8 + regular_font.getbbox("Ag")[3] + 18
    x_positions = [0]
    for width in column_widths:
        x_positions.append(x_positions[-1] + width)

    for row_index, wrapped_row in enumerate(wrapped_rows):
        row_height = header_height if row_index == 0 else row_heights[row_index - 1]
        fill = "#24476B" if row_index == 0 else (
            "#FFFFFF" if row_index % 2 else "#F5F7F9"
        )
        text_fill = "#FFFFFF" if row_index == 0 else "#212529"
        font = header_font if row_index == 0 else regular_font
        for column_index, lines in enumerate(wrapped_row):
            x = x_positions[column_index]
            draw.rectangle(
                (x, y, x_positions[column_index + 1], y + row_height),
                fill=fill,
                outline="#ADB5BD",
                width=1,
            )
            text_y = y + padding
            for line in lines:
                draw.text(
                    (x + padding, text_y),
                    line,
                    font=font,
                    fill=text_fill,
                )
                text_y += line_height
        y += row_height

    output = BytesIO()
    image_format = "PNG" if export_format == "png" else "JPEG"
    image.save(output, format=image_format, quality=92)
    response = HttpResponse(
        output.getvalue(),
        content_type="image/png" if image_format == "PNG" else "image/jpeg",
    )
    extension = "png" if image_format == "PNG" else "jpg"
    response["Content-Disposition"] = (
        f'attachment; filename="metallurgy-rejected-reports.{extension}"'
    )
    return response


@login_required(login_url="signin")
def export_metallurgy_rejected_reports(request, export_format):
    """Export the current user's authorized rejected reports."""
    if request.method != "GET":
        return HttpResponseNotAllowed(["GET"])

    export_format = export_format.lower()
    if export_format not in {"xlsx", "png", "jpg", "jpeg"}:
        return HttpResponseBadRequest("Unsupported export format.")

    context, response = _load_rejected_reports(request)
    if response:
        return response

    reports = context["rejected_reports"]
    if export_format == "xlsx":
        return _excel_export_response(reports)
    return _image_export_response(
        reports,
        "png" if export_format == "png" else "jpeg",
    )
