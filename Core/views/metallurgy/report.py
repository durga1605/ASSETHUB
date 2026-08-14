"""Django views for metallurgy ticket and report management."""

import json
import re
from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.timezone import now
from django.views.decorators.http import require_http_methods
from openpyxl.cell.cell import MergedCell

from Accounts.models import Employee
from Core.trigger import (
    notify_metallurgy_report_approved,
    notify_metallurgy_report_pending,
)
from Core.utils.createLog import CreateLog

from ...models.extra import AssetLogs, PlantReportPrefix
from ...models.metallurgy import (
    MetallurgyInstrument,
    MetallurgyReport,
    MetallurgyTicket,
    Specpartmaster,
)
from .masters import approval_users_qs_for_ticket
from .met_extras import build_filter_from_ticket


def _sync_specpartmaster(ticket, ticket_update_fields):
    """Best-effort sync of editable specs back to Specpartmaster."""
    if not ticket_update_fields:
        return

    master_filter = build_filter_from_ticket(ticket)
    if not master_filter:
        return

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
        return

    master_changed = False
    if (
        "case_micro_spec" in ticket_update_fields
        and part_master.case_micro != ticket.case_micro_spec
    ):
        part_master.case_micro = ticket.case_micro_spec
        master_changed = True
    if (
        "core_micro_spec" in ticket_update_fields
        and part_master.core_micro != ticket.core_micro_spec
    ):
        part_master.core_micro = ticket.core_micro_spec
        master_changed = True
    if "spec_gbo" in ticket_update_fields and part_master.gbo != ticket.spec_gbo:
        part_master.gbo = ticket.spec_gbo
        master_changed = True
    if (
        "spec_carbide" in ticket_update_fields
        and part_master.carbide != ticket.spec_carbide
    ):
        part_master.carbide = ticket.spec_carbide
        master_changed = True

    surface_min = _safe_master_float(ticket.spec_surface_min)
    surface_max = _safe_master_float(ticket.spec_surface_max)
    if "spec_surface_min" in ticket_update_fields and surface_min is not None:
        if part_master.surface_min != surface_min:
            part_master.surface_min = surface_min
            master_changed = True
    if "spec_surface_max" in ticket_update_fields and surface_max is not None:
        if part_master.surface_max != surface_max:
            part_master.surface_max = surface_max
            master_changed = True

    core_min = _safe_master_float(ticket.spec_core_min)
    core_max = _safe_master_float(ticket.spec_core_max)
    if "spec_core_min" in ticket_update_fields and core_min is not None:
        if part_master.core_min != core_min:
            part_master.core_min = core_min
            master_changed = True
    if "spec_core_max" in ticket_update_fields and core_max is not None:
        if part_master.core_max != core_max:
            part_master.core_max = core_max
            master_changed = True

    if master_changed:
        part_master.save()


def _depth_slug(depth_val):
    """Match operator input names: 0.05 -> pcd_005_1 style slug."""
    try:
        return f"{float(str(depth_val).strip()):.2f}".replace(".", "")
    except (ValueError, TypeError):
        return re.sub(r"[^\w]", "_", str(depth_val))


def _parse_hardness_spec(raw):
    """Parse combined hardness spec: '1.0-2.0', '>3.2', or single value."""
    text = (raw or "").strip()
    if not text:
        return "", ""
    if text.startswith(">"):
        return text, ""
    if "-" in text:
        min_val, max_val = text.split("-", 1)
        return min_val.strip(), max_val.strip()
    return text, ""


def _format_hardness_spec(min_val, max_val):
    """Build combined hardness spec for display / JSON storage."""
    min_text = "" if min_val is None else str(min_val).strip()
    max_text = "" if max_val is None else str(max_val).strip()
    if min_text.startswith(">"):
        return min_text
    if min_text and max_text:
        return f"{min_text}-{max_text}"
    return min_text or max_text


def _resolve_hardness_spec_display(obs_data, ticket, kind):
    """Prefer report JSON spec, then ticket min/max fields."""
    combined = str((obs_data or {}).get(f"spec_{kind}", "") or "").strip()
    if combined:
        return combined
    min_val = getattr(ticket, f"spec_{kind}_min", None)
    max_val = getattr(ticket, f"spec_{kind}_max", None)
    return _format_hardness_spec(min_val, max_val)


def _safe_master_float(value):
    """Convert ticket spec text to Specpartmaster FloatField when possible."""
    text = "" if value is None else str(value).strip()
    if not text or text.startswith(">"):
        return None
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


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


def _has_meaningful_row(row):
    """Return True when a depth row has any visible observation values."""
    if not row:
        return False
    depth = str(row.get("depth", "") or "").strip()
    surface = str(row.get("surface", "") or "").strip()
    core = str(row.get("core", "") or "").strip()
    for cell in row.get("pcd_cells") or []:
        if str(cell.get("value", "") or "").strip():
            return True
    for val in row.get("pcd_list") or []:
        if str(val or "").strip():
            return True
    pcd_values = row.get("pcd_values") or {}
    if any(str(val).strip() for val in pcd_values.values()):
        return True
    return bool(depth or surface or core)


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
    if not str(ticket.spec_surface_min or "").strip():
        ticket.spec_surface_min = safe_val(part_master.surface_min)
    if not str(ticket.spec_surface_max or "").strip():
        ticket.spec_surface_max = safe_val(part_master.surface_max)
    if not str(ticket.spec_core_min or "").strip():
        ticket.spec_core_min = safe_val(part_master.core_min)
    if not str(ticket.spec_core_max or "").strip():
        ticket.spec_core_max = safe_val(part_master.core_max)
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
                # Pattern: "LABEL: value" in same cell.
                if str(suffix).strip():
                    cell.value = f"{prefix}: {target}"
                else:
                    # Pattern: "LABEL:" with value in neighbor merged cell.
                    if not _set_cell_value_safe(ws, cell.row, cell.column + 1, target):
                        cell.value = f"{prefix}: {target}"
            else:
                # Pattern: label text in one cell, value in next cell.
                if not _set_cell_value_safe(ws, cell.row, cell.column + 1, target):
                    cell.value = target
            return True
    return False


def _set_row_value_after_label(ws, row_label, value):
    """Set value in the next column for a row label."""
    target = value or "-"
    label = str(row_label).strip().lower()
    for cell in _all_cells(ws):
        text = str(cell.value or "").strip().lower()
        if text == label:
            ws.cell(row=cell.row, column=cell.column + 1).value = target
            return True
    return False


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
    # Try next few columns to find writable target (merged-safe).
    for offset in range(1, 7):
        if _set_cell_value_safe(ws, cell.row, cell.column + offset, target_val):
            return True
    return False


def _hardness_row_maps(hardness_rows):
    """Build label/value maps from saved hardness_rows JSON (s1, r1, ...)."""
    surface_labels = {}
    surface_values = {}
    core_labels = {}
    core_values = {}
    if not isinstance(hardness_rows, dict):
        return surface_labels, surface_values, core_labels, core_values

    for entry in hardness_rows.get("surface", []) or []:
        if not isinstance(entry, dict):
            continue
        name = str(entry.get("name", "") or "")
        if not name.startswith("s"):
            continue
        label = str(entry.get("label", "") or "").strip()
        if label:
            surface_labels[name] = label
        surface_values[name] = str(entry.get("value", "") or "").strip()

    for entry in hardness_rows.get("core", []) or []:
        if not isinstance(entry, dict):
            continue
        name = str(entry.get("name", "") or "")
        if not name.startswith("r"):
            continue
        label = str(entry.get("label", "") or "").strip()
        if label:
            core_labels[name] = label
        core_values[name] = str(entry.get("value", "") or "").strip()

    return surface_labels, surface_values, core_labels, core_values


def _max_hardness_index(*maps):
    """Return highest numeric suffix among s1/r1 style keys."""
    max_idx = 0
    for mapping in maps:
        for key in mapping or {}:
            suffix = str(key)[1:]
            if suffix.isdigit():
                max_idx = max(max_idx, int(suffix))
    return max_idx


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

    hardness_rows = obs_data.get("hardness_rows") or {}
    (
        surface_label_map,
        surface_value_map,
        core_label_map,
        core_value_map,
    ) = _hardness_row_maps(hardness_rows)

    for idx, row in enumerate(depth_rows_raw):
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
        index_label = idx + 1
        surface_key = f"s{index_label}"
        core_key = f"r{index_label}"
        surface = surface_value_map.get(surface_key, "")
        if not surface:
            surface = str(row.get("surface", "") or "").strip()
        core = core_value_map.get(core_key, "")
        if not core:
            core = str(row.get("core", "") or "").strip()
        surface_label = (
            surface_label_map.get(surface_key, f"S{index_label}") if surface else ""
        )
        core_label = core_label_map.get(core_key, f"R{index_label}") if core else ""
        depth_rows.append(
            {
                "depth": row.get("depth", ""),
                "depth_slug": _depth_slug(row.get("depth", "")),
                "pcd_list": pcd_list,
                "pcd_cells": pcd_cells,
                "surface": surface,
                "core": core,
                "surface_label": surface_label,
                "core_label": core_label,
            }
        )

    max_hardness_idx = _max_hardness_index(
        surface_value_map, core_value_map, surface_label_map, core_label_map
    )
    if max_hardness_idx > len(depth_rows):
        for index_label in range(len(depth_rows) + 1, max_hardness_idx + 1):
            surface_key = f"s{index_label}"
            core_key = f"r{index_label}"
            depth_rows.append(
                {
                    "depth": "",
                    "depth_slug": "",
                    "pcd_list": ["" for _ in pcd_ids],
                    "pcd_cells": [{"id": pid, "value": ""} for pid in pcd_ids],
                    "surface": surface_value_map.get(surface_key, ""),
                    "core": core_value_map.get(core_key, ""),
                    "surface_label": surface_label_map.get(
                        surface_key, f"S{index_label}"
                    ),
                    "core_label": core_label_map.get(core_key, f"R{index_label}"),
                }
            )

    visible_depth_rows = [row for row in depth_rows if _has_meaningful_row(row)]
    depth_labels = [row.get("depth") for row in depth_rows]
    pcd_values = [row.get("pcd_list", [""])[0] for row in depth_rows]
    hardness_blank_rowspan = 0

    obs_table_split = False
    obs_depth_left = visible_depth_rows
    obs_depth_right = []

    return {
        "obs_data": obs_data,
        "depth_rows": depth_rows,
        "visible_depth_rows": visible_depth_rows,
        "obs_table_split": obs_table_split,
        "obs_depth_left": obs_depth_left,
        "obs_depth_right": obs_depth_right,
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
        "spec_surface_display": _resolve_hardness_spec_display(
            obs_data, report.ticket, "surface"
        ),
        "spec_core_display": _resolve_hardness_spec_display(
            obs_data, report.ticket, "core"
        ),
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
            carbide_obs = (
                request.POST.get("carbide_micro")
                or request.POST.get("obs_carbide")
                or ""
            ).strip()
            report.disposition = request.POST.get("disposition", "In Progress").strip()
            report.remarks = request.POST.get("remarks", "").strip()
            report.micro_case_magnification = request.POST.get(
                "micro_case_magnification", ""
            )

            report.micro_core_magnification = request.POST.get(
                "micro_core_magnification", ""
            )

            report.micro_gbo_magnification = request.POST.get(
                "micro_gbo_magnification", ""
            )

            report.micro_carbide_magnification = request.POST.get(
                "micro_carbide_magnification", ""
            )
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
            print(raw_ot)
            if raw_ot:
                try:
                    parsed_hidden = json.loads(raw_ot)
                    if not isinstance(parsed_hidden, dict):
                        parsed_hidden = {}
                except json.JSONDecodeError:
                    parsed_hidden = {}

            spec_surface_combined = None
            spec_core_combined = None
            if "spec_surface_scale" in request.POST:
                spec_surface_combined = request.POST.get(
                    "spec_surface_scale", ""
                ).strip()
            if "spec_core_scale" in request.POST:
                spec_core_combined = request.POST.get("spec_core_scale", "").strip()
            if spec_surface_combined is None and parsed_hidden.get("spec_surface"):
                spec_surface_combined = str(
                    parsed_hidden.get("spec_surface", "")
                ).strip()
            if spec_core_combined is None and parsed_hidden.get("spec_core"):
                spec_core_combined = str(parsed_hidden.get("spec_core", "")).strip()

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
                merged_obs["carbide"] = carbide_obs or summary_block.get(
                    "carbide",
                    merged_obs.get("carbide", ""),
                )
                merged_obs["hardness_rows"] = parsed_hidden.get(
                    "hardness_rows",
                    merged_obs.get("hardness_rows", {"surface": [], "core": []}),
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
                    "carbide": carbide_obs,
                }

            obs_table = dict(report.observation_table or {})
            if spec_surface_combined is not None:
                obs_table["spec_surface"] = spec_surface_combined
            if spec_core_combined is not None:
                obs_table["spec_core"] = spec_core_combined
            report.observation_table = obs_table

            ticket.case_micro_spec = request.POST.get("case_micro_spec", "").strip()
            ticket.core_micro_spec = request.POST.get("core_micro_spec", "").strip()
            ticket_update_fields = ["case_micro_spec", "core_micro_spec"]

            # Surface / core hardness specs (form fields: spec_surface_scale, spec_core_scale)
            if spec_surface_combined is not None:
                spec_surface_min, spec_surface_max = _parse_hardness_spec(
                    spec_surface_combined
                )
                ticket.spec_surface_min = spec_surface_min or None
                ticket.spec_surface_max = spec_surface_max or None
                ticket_update_fields.extend(["spec_surface_min", "spec_surface_max"])
            elif "spec_surface_scale" in request.POST:
                spec_surface_min, spec_surface_max = _parse_hardness_spec(
                    request.POST.get("spec_surface_scale", "")
                )
                ticket.spec_surface_min = spec_surface_min or None
                ticket.spec_surface_max = spec_surface_max or None
                ticket_update_fields.extend(["spec_surface_min", "spec_surface_max"])
            else:
                spec_surface_raw = request.POST.get("spec_surface", "").strip()
                spec_surface_min = request.POST.get("spec_surface_min", "").strip()
                spec_surface_max = request.POST.get("spec_surface_max", "").strip()
                if spec_surface_raw:
                    spec_surface_min, spec_surface_max = _parse_hardness_spec(
                        spec_surface_raw
                    )
                if spec_surface_min:
                    ticket.spec_surface_min = spec_surface_min
                    ticket_update_fields.append("spec_surface_min")
                if spec_surface_max or spec_surface_raw:
                    ticket.spec_surface_max = spec_surface_max
                    ticket_update_fields.append("spec_surface_max")

            if spec_core_combined is not None:
                spec_core_min, spec_core_max = _parse_hardness_spec(spec_core_combined)
                ticket.spec_core_min = spec_core_min or None
                ticket.spec_core_max = spec_core_max or None
                ticket_update_fields.extend(["spec_core_min", "spec_core_max"])
            elif "spec_core_scale" in request.POST:
                spec_core_min, spec_core_max = _parse_hardness_spec(
                    request.POST.get("spec_core_scale", "")
                )
                ticket.spec_core_min = spec_core_min or None
                ticket.spec_core_max = spec_core_max or None
                ticket_update_fields.extend(["spec_core_min", "spec_core_max"])
            else:
                spec_core_raw = request.POST.get("spec_core", "").strip()
                spec_core_min = request.POST.get("spec_core_min", "").strip()
                spec_core_max = request.POST.get("spec_core_max", "").strip()
                if spec_core_raw:
                    spec_core_min, spec_core_max = _parse_hardness_spec(spec_core_raw)
                if spec_core_min:
                    ticket.spec_core_min = spec_core_min
                    ticket_update_fields.append("spec_core_min")
                if spec_core_max or spec_core_raw:
                    ticket.spec_core_max = spec_core_max
                    ticket_update_fields.append("spec_core_max")
            if "spec_gbo" in request.POST:
                ticket.spec_gbo = request.POST.get("spec_gbo", "").strip()
                ticket_update_fields.append("spec_gbo")
            if "spec_carbide" in request.POST:
                ticket.spec_carbide = request.POST.get("spec_carbide", "").strip()
                ticket_update_fields.append("spec_carbide")
            ticket.save(update_fields=ticket_update_fields)

            report.instruments_used = request.POST.getlist("instruments_used")
            report.inspected_date = now()
            report.submitted_by = (
                request.user.username if request.user.is_authenticated else "Unknown"
            )

            try:
                report.save()
                try:
                    _sync_specpartmaster(ticket, ticket_update_fields)
                except Exception as master_exc:
                    print("Specpartmaster sync:", master_exc)
                CreateLog(
                    request,
                    "1",
                    f"Updated metallurgy report for ticket {report_register_no}",
                )
                try:
                    notify_metallurgy_report_pending(
                        ticket, report, report.submitted_by, request=request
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
        ticket.refresh_from_db()
        ticket = _ticket_master_fallback(ticket)
        obs_ctx = _build_observation_context(report)
        obs_data = obs_ctx["obs_data"]

        approval_users = approval_users_qs_for_ticket(ticket)
        # ---------------- Instrument Filter ----------------
        instrument_filter = {
            "plant": ticket.plant,
        }

        # Division-wise plants
        if ticket.division:
            instrument_filter["division"] = ticket.division

        instrument_choices = MetallurgyInstrument.objects.filter(
            **instrument_filter
        ).order_by("instrument_id")

        next_verify_report = (
            MetallurgyReport.objects.filter(
                ticket__plant=ticket.plant,
                ticket__division=ticket.division,
            )
            .filter(
                Q(verified_by__isnull=True) | Q(verified_by=""),
            )
            .exclude(ticket__report_register_no=report_register_no)
            .order_by("-inspected_date")
            .values_list("ticket__report_register_no", flat=True)
            .first()
        )

        next_approve_report = (
            MetallurgyReport.objects.filter(
                ticket__plant=ticket.plant,
                ticket__division=ticket.division,
            )
            .filter(
                ~Q(verified_by__isnull=True),
                ~Q(verified_by=""),
            )
            .filter(
                Q(approved_by__isnull=True) | Q(approved_by=""),
            )
            .exclude(ticket__report_register_no=report_register_no)
            .order_by("-inspected_date")
            .values_list("ticket__report_register_no", flat=True)
            .first()
        )

        return render(
            request,
            "metallurgy/view_report.html",
            {
                "report": report,
                "ticket": ticket,
                "show_gbo_carbide": bool(
                    (ticket.spec_gbo and str(ticket.spec_gbo).strip())
                    or (ticket.spec_carbide and str(ticket.spec_carbide).strip())
                ),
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
                "spec_surface_display": obs_ctx["spec_surface_display"],
                "spec_core_display": obs_ctx["spec_core_display"],
                "observation_snapshot": obs_data,
                "case_micro": obs_data.get("case_micro", "-"),
                "core_micro": obs_data.get("core_micro", "-"),
                "gbo": obs_data.get("gbo", "-"),
                "carbide": obs_data.get("carbide", "-"),
                "carbide_value": obs_data.get("carbide") or "",
                "instrument_table": report.instruments_used or [],
                "approval_users": approval_users,
                "user_role": user_role,
                "metallurgy_ajax_urls": {
                    "verify": reverse(
                        "verify_ticket", args=[ticket.report_register_no]
                    ),
                    "approve": reverse(
                        "approve_ticket", args=[ticket.report_register_no]
                    ),
                },
                "instrument_choices": instrument_choices,
                "next_verify_report": next_verify_report,
                "next_approve_report": next_approve_report,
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

        verified_by = met_apr_usr.employee_name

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

        approved_by = met_apr_usr.employee_name

        # Update ticket
        ticket.approved_by = approved_by
        ticket.save(update_fields=["approved_by"])

        # Update linked report
        if report:
            report.approved_by = approved_by
            report.save(update_fields=["approved_by"])

        try:
            notify_metallurgy_report_approved(
                ticket,
                report,
                approved_by,
                request=request,
            )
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
        ).order_by("-id")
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


@login_required(login_url="signin")
def export_metallurgy_pdf(request, report_register_no):
    """Render a print-ready HTML page matching the Excel template layout."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id

    if user_role not in ["1", "2", "3a", "3b", "4a", "4b", "4c", "5a", "5b", "6"]:
        AssetLogs.log(request, "2", "Unauthorized access to export_metallurgy_pdf")
        logout(request)
        return redirect("signin")

    report = get_object_or_404(
        MetallurgyReport, ticket__report_register_no=report_register_no
    )
    ticket = report.ticket
    # ---------------- Instrument Filter ----------------
    instrument_filter = {
        "plant": ticket.plant,
    }

    # Division-wise plants
    if ticket.division:
        instrument_filter["division"] = ticket.division

    instrument_choices = MetallurgyInstrument.objects.filter(
        **instrument_filter
    ).order_by("instrument_id")
    ticket = _ticket_master_fallback(report.ticket)
    obs_ctx = _build_observation_context(report)
    obs_data = obs_ctx["obs_data"]
    # ---------------- Report Prefix ----------------

    plant = ticket.plant
    division = ticket.division

    prefix_obj = PlantReportPrefix.objects.filter(
        plant=plant,
        is_active=True,
    ).first()

    prefix = prefix_obj.prefix if prefix_obj else "HT"

    report_prefix = f"{prefix}/IR-01"

    # ---------------- Plant Header ----------------

    plant_name = plant.name if plant else "L.G.BALAKRISHNAN & BROS LTD"

    if division:
        plant_header = f"{plant_name} - {division.name}"
    else:
        plant_header = plant_name
    return render(
        request,
        "metallurgy/pdf_report.html",
        {
            "report": report,
            "ticket": ticket,
            "show_gbo_carbide": bool(
                (ticket.spec_gbo and str(ticket.spec_gbo).strip())
                or (ticket.spec_carbide and str(ticket.spec_carbide).strip())
            ),
            "depth_rows": obs_ctx["depth_rows"],
            "visible_depth_rows": obs_ctx.get(
                "visible_depth_rows", obs_ctx["depth_rows"]
            ),
            "obs_table_split": obs_ctx.get("obs_table_split", False),
            "obs_depth_left": obs_ctx.get(
                "obs_depth_left", obs_ctx.get("visible_depth_rows", [])
            ),
            "obs_depth_right": obs_ctx.get("obs_depth_right", []),
            "hardness_blank_rowspan": obs_ctx.get("hardness_blank_rowspan", 0),
            "spec_surface_display": obs_ctx["spec_surface_display"],
            "spec_core_display": obs_ctx["spec_core_display"],
            "pcd_columns": obs_ctx["pcd_columns"],
            "carbide": obs_data.get("carbide", "-"),
            "instrument_table": report.instruments_used or [],
            # flat S1-S5 / R1-R5 for template
            "surface_values": [r["surface"] for r in obs_ctx["depth_rows"]],
            "core_values": [r["core"] for r in obs_ctx["depth_rows"]],
            # chart data as JSON for JS
            "chart_depths": [r["depth"] for r in obs_ctx["depth_rows"]],
            "chart_pcd_series": [
                {
                    "label": col["label"],
                    "values": [
                        next(
                            (
                                c["value"]
                                for c in r["pcd_cells"]
                                if str(c["id"]) == str(col["id"])
                            ),
                            "",
                        )
                        for r in obs_ctx["depth_rows"]
                    ],
                }
                for col in obs_ctx["pcd_columns"]
            ],
            "chart_cutoff": report.cut_off_value if report.cut_off_value else 550,
            "plant_header": plant_header,
            "division": division,
            "plant_name": plant_name,
            "report_prefix": report_prefix,
            "instrument_choice": instrument_choices,
        },
    )
