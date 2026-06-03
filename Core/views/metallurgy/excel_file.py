"""Excel export helpers for metallurgy report download."""

import base64
import json
import traceback
from io import BytesIO
from pathlib import Path

import openpyxl
from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from openpyxl import styles as openpyxl_styles
from openpyxl.cell.cell import MergedCell
from openpyxl.chart import LineChart, Reference
from openpyxl.drawing.image import Image as XLImage
from PIL import Image as PILImage

from Core.utils.createLog import CreateLog

from ...models.metallurgy import MetallurgyReport


def _resolve_excel_template_path():
    """Resolve Case Carburising template path from common locations."""
    filename = "Case Carburising With GBO (1).xlsx"
    base_dir = Path(getattr(settings, "BASE_DIR", Path.cwd()))
    candidates = [
        base_dir / filename,
        base_dir.parent / filename,
        base_dir / "Core" / "templates" / "metallurgy" / filename,
        base_dir / "Core" / "static" / "internal" / "excel" / filename,
    ]
    for path in candidates:
        if path.exists() and path.is_file():
            return path
    return None


def _resolve_logo_path(*names):
    """Resolve logo image path from common static folders."""
    base_dir = Path(getattr(settings, "BASE_DIR", Path.cwd()))
    for name in names:
        candidates = [
            base_dir / "Core" / "static" / "assets" / "img" / name,
            base_dir / "static" / "assets" / "img" / name,
        ]
        for path in candidates:
            if path.exists() and path.is_file():
                return path
    return None


def _all_cells(ws, max_rows=220, max_cols=24):
    """Yield a bounded set of worksheet cells for label matching."""
    for row in ws.iter_rows(min_row=1, max_row=max_rows, min_col=1, max_col=max_cols):
        yield from row


def _set_cell_value_safe(ws, row, col, value):
    """Set cell value safely even when target is part of merged range."""
    target = ws.cell(row=row, column=col)
    if not isinstance(target, MergedCell):
        target.value = value
        return True

    for merged in ws.merged_cells.ranges:
        if target.coordinate in merged:
            anchor = ws.cell(row=merged.min_row, column=merged.min_col)
            if not isinstance(anchor, MergedCell):
                anchor.value = value
                return True
            break
    return False


def _set_value_by_label_fragment(ws, label_fragment, value):
    """Set value for label patterns in same cell or adjacent cell."""
    target = value or "-"
    fragment = str(label_fragment).strip().lower()
    for cell in _all_cells(ws):
        text = str(cell.value or "").strip()
        if not text:
            continue
        if fragment in text.lower():
            if ":" in text:
                prefix, suffix = text.split(":", 1)
                if str(suffix).strip():
                    cell.value = f"{prefix}: {target}"
                else:
                    if not _set_cell_value_safe(ws, cell.row, cell.column + 1, target):
                        cell.value = f"{prefix}: {target}"
            else:
                if not _set_cell_value_safe(ws, cell.row, cell.column + 1, target):
                    cell.value = target
            return True
    return False


def _find_cell_by_fragment(ws, text_fragment, max_rows=260, max_cols=30):
    """Find first cell containing text fragment (case-insensitive)."""
    needle = str(text_fragment or "").strip().lower()
    if not needle:
        return None
    for cell in _all_cells(ws, max_rows=max_rows, max_cols=max_cols):
        txt = str(cell.value or "").strip().lower()
        if needle in txt:
            return cell
    return None


def _set_value_next_to_label(ws, label_fragment, value):
    """Set value in adjacent right cell when label cell found."""
    cell = _find_cell_by_fragment(ws, label_fragment)
    if not cell:
        return False
    target_val = value or "-"
    for offset in range(1, 7):
        if _set_cell_value_safe(ws, cell.row, cell.column + offset, target_val):
            return True
    return False


def _clear_cells_right(ws, row, start_col, width):
    """Clear a row range safely (merged-cell aware)."""
    for col in range(start_col, start_col + width):
        _set_cell_value_safe(ws, row, col, "")


def export_metallurgy_excel(request, report_register_no):
    """Export metallurgy report to Excel file."""
    report = get_object_or_404(
        MetallurgyReport, ticket__report_register_no=report_register_no
    )

    observation_data = report.observation_table or {}
    depth_rows = observation_data.get("depth_values", [])
    traverse_values = report.traverse_values or {}
    instruments_used = report.instruments_used or []

    chart_image_data = None
    if request.method == "POST":
        data = json.loads(request.body)
        chart_base64 = data.get("chart")
        if chart_base64:
            chart_image_data = base64.b64decode(chart_base64.split(",")[1])

    template_path = _resolve_excel_template_path()
    if template_path:
        wb = openpyxl.load_workbook(template_path)
        ws = wb.active

        # Remove stale reference values in dynamic zones before writing fresh data.
        spec_row = _find_cell_by_fragment(ws, "SPECIFICATION")
        if spec_row:
            _clear_cells_right(ws, spec_row.row, spec_row.column + 1, 10)
        obs_row = _find_cell_by_fragment(ws, "OBSERVATION")
        if obs_row:
            _clear_cells_right(ws, obs_row.row, obs_row.column + 1, 10)

        depth_header = _find_cell_by_fragment(ws, "CASE DEPTH")
        micro_row = _find_cell_by_fragment(ws, "MICROSTRUCTURE")
        if depth_header and micro_row:
            for r in range(depth_header.row + 1, micro_row.row):
                for c in range(depth_header.column, depth_header.column + 10):
                    _set_cell_value_safe(ws, r, c, "")

        _set_value_by_label_fragment(ws, "Vendor", report.ticket.vendor_details)
        _set_value_by_label_fragment(ws, "HT Batch No", report.ticket.batch_number)
        _set_value_by_label_fragment(ws, "Report No", report.ticket.report_register_no)
        _set_value_by_label_fragment(ws, "Part Number", report.ticket.part_number)
        _set_value_by_label_fragment(
            ws,
            "Batch Qty",
            f"{report.ticket.batch_qty or '-'} ({report.ticket.batch_qty_scale or ''})",
        )
        _set_value_by_label_fragment(ws, "HT Date", str(report.ticket.date or "-"))
        _set_value_by_label_fragment(ws, "Part Name", report.ticket.part_name)
        _set_value_by_label_fragment(ws, "Sampling Qty", report.ticket.sampling_qty)
        _set_value_by_label_fragment(ws, "IOM Ref No", report.ticket.reference_no)
        _set_value_by_label_fragment(ws, "Shift", report.ticket.shift)
        _set_value_by_label_fragment(ws, "Process", report.ticket.process)
        _set_value_by_label_fragment(
            ws,
            "Inspected Date",
            (
                report.inspected_date.strftime("%d.%m.%Y")
                if report.inspected_date
                else "-"
            ),
        )
        _set_value_by_label_fragment(ws, "Material Grade", report.ticket.material_grade)
        _set_value_by_label_fragment(ws, "Customer Name", report.ticket.customer_name)
        _set_value_by_label_fragment(
            ws, "Customer Part No", report.ticket.customer_part_no
        )
        _set_value_next_to_label(ws, "Vendor", report.ticket.vendor_details)
        _set_value_next_to_label(ws, "HT Batch No", report.ticket.batch_number)
        _set_value_next_to_label(ws, "Report No", report.ticket.report_register_no)
        _set_value_next_to_label(ws, "Part Number", report.ticket.part_number)
        _set_value_next_to_label(
            ws,
            "Batch Qty",
            f"{report.ticket.batch_qty or '-'} {report.ticket.batch_qty_scale or ''}",
        )
        _set_value_next_to_label(ws, "HT Date", str(report.ticket.date or "-"))
        _set_value_next_to_label(ws, "Part Name", report.ticket.part_name)
        _set_value_next_to_label(ws, "Sampling Qty", report.ticket.sampling_qty)
        _set_value_next_to_label(ws, "IOM Ref No", report.ticket.reference_no)
        _set_value_next_to_label(ws, "Process", report.ticket.process)
        _set_value_next_to_label(
            ws,
            "Inspected Date",
            (
                report.inspected_date.strftime("%d-%m-%Y")
                if report.inspected_date
                else "-"
            ),
        )
        _set_value_next_to_label(ws, "Material", report.ticket.material_grade)
        _set_value_next_to_label(ws, "Customer", report.ticket.customer_name)
        _set_value_by_label_fragment(ws, "Checked By", report.checked_by)
        _set_value_by_label_fragment(ws, "Verified By", report.verified_by)
        _set_value_by_label_fragment(ws, "Approved By", report.approved_by)
        _set_value_next_to_label(ws, "Disposition", report.disposition)
        _set_value_next_to_label(ws, "Remarks", report.remarks)

        spec_surface = (
            f"{report.ticket.spec_surface_min or ''}-{report.ticket.spec_surface_max or ''}"
            f" ({report.ticket.spec_surface_scale or ''})"
        ).strip()
        spec_core = (
            f"{report.ticket.spec_core_min or ''}-{report.ticket.spec_core_max or ''}"
            f" ({report.ticket.spec_core_scale or ''})"
        ).strip()
        spec_ecd = (
            f"{report.ticket.spec_casedepth_min or ''}-{report.ticket.spec_casedepth_max or ''}"
            f" ({report.ticket.spec_casedepth_scale or ''})"
        ).strip()
        carbide_val = (observation_data.get("carbide") or "").strip()
        ecd_val = report.effective_case_depth or "-"
        if isinstance(ecd_val, dict):
            ecd_val = ", ".join([f"{k}:{v}" for k, v in ecd_val.items()])

        spec_row = _find_cell_by_fragment(ws, "SPECIFICATION")
        if spec_row:
            vals = [
                spec_surface or "-",
                spec_core or "-",
                spec_ecd or "-",
                report.ticket.case_micro_spec or "-",
                report.ticket.core_micro_spec or "-",
                report.ticket.spec_gbo or "-",
                report.ticket.spec_carbide or "-",
            ]
            for i, val in enumerate(vals, start=1):
                _set_cell_value_safe(ws, spec_row.row, spec_row.column + i, val)

        obs_row = _find_cell_by_fragment(ws, "OBSERVATION")
        if obs_row:
            vals = [
                report.surface_hardness or "-",
                report.core_hardness or "-",
                ecd_val,
                report.case_micro or "-",
                report.core_micro or "-",
                report.gbo or "-",
                carbide_val or "-",
            ]
            for i, val in enumerate(vals, start=1):
                _set_cell_value_safe(ws, obs_row.row, obs_row.column + i, val)

        depth_header = _find_cell_by_fragment(ws, "CASE DEPTH")
        chart_start_row = None
        chart_end_row = None
        if depth_header and depth_rows:
            start_row = depth_header.row + 1
            start_col = depth_header.column
            for idx, row_data in enumerate(depth_rows):
                _set_cell_value_safe(
                    ws,
                    start_row + idx,
                    start_col,
                    row_data.get("depth", ""),
                )
                _set_cell_value_safe(
                    ws,
                    start_row + idx,
                    start_col + 1,
                    row_data.get("pcd")
                    or (row_data.get("pcd_values") or {}).get("1")
                    or "",
                )
                _set_cell_value_safe(
                    ws,
                    start_row + idx,
                    start_col + 2,
                    row_data.get("surface", ""),
                )
                _set_cell_value_safe(
                    ws,
                    start_row + idx,
                    start_col + 4,
                    row_data.get("core", ""),
                )
            chart_start_row = start_row
            chart_end_row = start_row + len(depth_rows) - 1

            ecd_row = _find_cell_by_fragment(ws, "Effective Case Depth")
            if ecd_row:
                _set_cell_value_safe(ws, ecd_row.row, ecd_row.column + 1, ecd_val)

        if chart_start_row and chart_end_row and chart_end_row >= chart_start_row:
            try:
                chart = LineChart()
                chart.title = "HARDNESS TRAVERSE"
                chart.y_axis.title = "HV"
                chart.x_axis.title = "Case Depth (mm)"
                x_ref = Reference(
                    ws,
                    min_col=depth_header.column,
                    min_row=chart_start_row,
                    max_row=chart_end_row,
                )
                y_ref = Reference(
                    ws,
                    min_col=depth_header.column + 1,
                    min_row=chart_start_row,
                    max_row=chart_end_row,
                )
                chart.add_data(y_ref, titles_from_data=False)
                chart.set_categories(x_ref)
                chart.height = 6
                chart.width = 10
                chart_anchor = _find_cell_by_fragment(ws, "HARDNESS TRAVERSE")
                ws.add_chart(chart, chart_anchor.coordinate if chart_anchor else "H12")
            except Exception:
                CreateLog(
                    request,
                    "ERROR",
                    f"Failed to add chart image: {traceback.format_exc()}",
                )

        if not getattr(ws, "_images", []):
            lgb_logo = _resolve_logo_path("LGB_logo.png", "LGB_Logo.png")
            rolon_logo = _resolve_logo_path("LGB_rolon.png", "Logo_rolon.png")
            if lgb_logo:
                try:
                    logo_img = XLImage(str(lgb_logo))
                    logo_img.width = 95
                    logo_img.height = 32
                    ws.add_image(logo_img, "A1")
                except Exception:
                    CreateLog(
                        request,
                        "ERROR",
                        f"Failed to add logo image: {traceback.format_exc()}",
                    )
            if rolon_logo:
                try:
                    rolon_img = XLImage(str(rolon_logo))
                    rolon_img.width = 95
                    rolon_img.height = 32
                    ws.add_image(rolon_img, "J1")
                except Exception:
                    CreateLog(
                        request,
                        "ERROR",
                        f"Failed to add logo image: {traceback.format_exc()}",
                    )

        output = BytesIO()
        wb.save(output)
        output.seek(0)
        response = HttpResponse(
            output.read(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = (
            f'attachment; filename="Metallurgy_Report_{report_register_no}.xlsx"'
        )
        return response

    # Fallback generated workbook
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Metallurgy Report"

    ws.column_dimensions["A"].width = 25
    ws.column_dimensions["B"].width = 15
    ws.column_dimensions["C"].width = 15
    ws.column_dimensions["D"].width = 15
    ws.column_dimensions["E"].width = 15
    ws.column_dimensions["F"].width = 15
    ws.column_dimensions["G"].width = 15
    ws.column_dimensions["H"].width = 15

    ws.merge_cells("A1:H1")
    ws["A1"] = "L.G. BALAKRISHNAN & BROS LTD"
    ws["A1"].font = openpyxl_styles.Font(bold=True, size=14)
    ws.merge_cells("A2:H2")
    ws["A2"] = "METALLURGICAL REPORT"
    ws["A2"].font = openpyxl_styles.Font(bold=True, size=12)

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

    spec_surface = (
        f"{report.ticket.spec_surface_min or ''} -"
        f"{report.ticket.spec_surface_max or ''} ({report.ticket.spec_surface_scale or ''})".strip()
    )
    spec_core = (
        f"{report.ticket.spec_core_min or ''} -"
        f"{report.ticket.spec_core_max or ''} ({report.ticket.spec_core_scale or ''})".strip()
    )
    spec_ecd = (
        f"{report.ticket.spec_casedepth_min or ''} -"
        f"{report.ticket.spec_casedepth_max or ''} ({report.ticket.spec_casedepth_scale or ''})".strip()
    )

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
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=3)
    ws.cell(row=row, column=1).value = "INSTRUMENTS USED FOR METALLURGICAL INSPECTION"
    ws.cell(row=row, column=1).font = openpyxl_styles.Font(bold=True)
    ws.cell(row=row, column=1).fill = openpyxl_styles.PatternFill(
        start_color="D3D3D3", fill_type="solid"
    )
    row += 1
    ws.append([", ".join(instruments_used) if instruments_used else "-"])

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

    if chart_image_data:
        try:
            chart_img = PILImage.open(BytesIO(chart_image_data))
            chart_path = BytesIO()
            chart_img.save(chart_path, format="PNG")
            chart_path.seek(0)
            excel_img = XLImage(chart_path)
            ws.add_image(excel_img, f"A{ws.max_row + 3}")
        except Exception:
            CreateLog(
                request, "ERROR", f"Failed to add chart image: {traceback.format_exc()}"
            )

    output = BytesIO()
    wb.save(output)
    output.seek(0)

    response = HttpResponse(
        output.read(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = (
        f'attachment; filename="Metallurgy_Report_{report_register_no}.xlsx"'
    )
    return response
