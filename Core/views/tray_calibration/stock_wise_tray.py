"""Views for Stock Wise Tray and Stock Location master CRUD."""

import json
from datetime import datetime

from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from Accounts.models import Employee
from Core.models.extra import AssetLogs
from Core.models.tray_calibration import (
    StockLocation,
    StoreWiseTraystock,
    TrayTypeMaster,
)
from Core.utils.createLog import CreateLog

from .utils import (
    ALLOWED_ROLES,
    READ_ONLY_ROLES,
    apply_division_filter,
    get_plant_division_filter,
    get_plant_division_objects,
    json_error,
    log_error,
    log_info,
)

# ─────────────────────────────────────────────────────────────────────────────
# Stock Location — Master Page
# ─────────────────────────────────────────────────────────────────────────────


@login_required(login_url="signin")
def stock_location_master(request):
    """Render the Stock Location Master page (AJAX CRUD)."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id

    if user_role not in ALLOWED_ROLES:
        AssetLogs.log(request, "2", "Unauthorized access to stock_location_master")
        CreateLog(request, "ERROR", "Unauthorized access to stock_location_master")
        logout(request)
        return redirect("signin")

    return render(
        request,
        "tray_calibration/stock_location_master.html",
        {"page_title": "Stock Location Master"},
    )


# ─────────────────────────────────────────────────────────────────────────────
# Stock Location — AJAX API
# ─────────────────────────────────────────────────────────────────────────────


def _parse_json(request):
    """Parse request body as JSON. Return (payload, error_response)."""
    try:
        return json.loads(request.body), None
    except (json.JSONDecodeError, ValueError):
        return None, json_error("Invalid JSON.")


def _is_read_only(request):
    return Employee.objects.filter(
        employee_code=request.user, role__role_id__in=READ_ONLY_ROLES
    ).exists()


@login_required(login_url="signin")
def stock_location_list(request):
    """AJAX GET — list stock locations for the current plant/division."""
    _, plant_filter, plant_code, selected_division = get_plant_division_filter(request)
    if plant_code is None:
        return JsonResponse([], safe=False)
    tray_filter = apply_division_filter(plant_filter, plant_code, selected_division)
    data = list(
        StockLocation.objects.filter(**tray_filter).values(
            "id", "location_name", "is_active"
        )
    )
    for row in data:
        row["id"] = str(row["id"])
    return JsonResponse(data, safe=False)


@login_required(login_url="signin")
@require_POST
def stock_location_create(request):
    """AJAX POST — create a stock location."""
    if _is_read_only(request):
        log_error(request, "Stock Location CREATE denied: read-only role")
        return json_error("Permission denied.", 403)

    payload, err = _parse_json(request)
    if err:
        return err

    name = (payload.get("location_name") or "").strip().upper()
    if not name:
        return json_error("Location name is required.")

    _, plant_filter, plant_code, selected_division = get_plant_division_filter(request)
    if plant_code is None:
        return json_error("Plant not selected.", 400)

    tray_filter = apply_division_filter(plant_filter, plant_code, selected_division)
    if StockLocation.objects.filter(location_name=name, **tray_filter).exists():
        log_error(request, f"Stock Location CREATE duplicate: '{name}'")
        return json_error("Location already exists.")

    plant, division = get_plant_division_objects(plant_code, selected_division)
    obj = StockLocation.objects.create(
        plant=plant, division=division, location_name=name
    )
    log_info(request, f"Stock Location CREATED: '{name}', Plant={plant_code}")
    return JsonResponse(
        {"id": str(obj.id), "location_name": obj.location_name}, status=201
    )


@login_required(login_url="signin")
@require_POST
def stock_location_update(request):
    """AJAX POST — update a stock location."""
    payload, err = _parse_json(request)
    if err:
        return err

    obj_id = payload.get("id")
    name = (payload.get("location_name") or "").strip().upper()
    if not obj_id or not name:
        return json_error("id and location_name required.")

    obj = get_object_or_404(StockLocation, id=obj_id)
    old_name = obj.location_name
    obj.location_name = name
    obj.save()
    log_info(request, f"Stock Location UPDATED: '{old_name}' → '{name}', id={obj_id}")
    return JsonResponse({"id": str(obj.id), "location_name": obj.location_name})


@login_required(login_url="signin")
@require_POST
def stock_location_delete(request):
    """AJAX POST — delete a stock location."""
    if _is_read_only(request):
        log_error(request, "Stock Location DELETE denied: read-only role")
        return json_error("Permission denied.", 403)

    payload, err = _parse_json(request)
    if err:
        return err

    obj_id = payload.get("id")
    if not obj_id:
        return json_error("id required.")

    obj = get_object_or_404(StockLocation, id=obj_id)
    name = obj.location_name
    obj.delete()
    log_info(request, f"Stock Location DELETED: '{name}', id={obj_id}")
    return JsonResponse({"detail": "Deleted."})


# ─────────────────────────────────────────────────────────────────────────────
# Stock Wise Tray — List
# ─────────────────────────────────────────────────────────────────────────────


@login_required(login_url="signin")
def stock_wise_tray_list(request):
    """List stock wise tray records for the current plant/division."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id

    if user_role not in ALLOWED_ROLES:
        AssetLogs.log(request, "2", "Unauthorized access to stock_wise_tray_list")
        CreateLog(request, "ERROR", "Unauthorized access to stock_wise_tray_list")
        logout(request)
        return redirect("signin")

    _, plant_filter, plant_code, selected_division = get_plant_division_filter(request)
    if plant_code is None:
        return redirect("select_plant")

    tray_filter = apply_division_filter(plant_filter, plant_code, selected_division)

    stock_trays = (
        StoreWiseTraystock.objects.filter(**tray_filter)
        .select_related("tray_type", "issued_location", "plant", "division")
        .order_by("-date", "-created_at")
    )

    stock_data = []
    for s in stock_trays:
        stock_data.append(
            {
                "id": str(s.id),
                "date": s.date,
                "tray_type_name": s.tray_type.tray_type if s.tray_type else "",
                "opening_qty": s.opening_qty,
                "issued_qty": s.issued_qty,
                "received_qty": s.received_qty,
                "closing_qty": s.closing_qty,
                "location_name": (
                    s.issued_location.location_name if s.issued_location else ""
                ),
            }
        )

    tray_types = sorted(
        list(
            set(
                s.tray_type.tray_type
                for s in stock_trays
                if s.tray_type and s.tray_type.tray_type
            )
        )
    )

    return render(
        request,
        "tray_calibration/stock_wise_tray_list.html",
        {
            "page_title": "Stock Wise Tray",
            "stock_data": stock_data,
            "tray_types": tray_types,
        },
    )


# ─────────────────────────────────────────────────────────────────────────────
# Stock Wise Tray — Add
# ─────────────────────────────────────────────────────────────────────────────


@login_required(login_url="signin")
def add_stock_wise_tray(request):
    """Add a new stock wise tray record."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id

    if user_role not in ALLOWED_ROLES:
        AssetLogs.log(request, "2", "Unauthorized access to add_stock_wise_tray")
        CreateLog(request, "ERROR", "Unauthorized access to add_stock_wise_tray")
        logout(request)
        return redirect("signin")

    _, plant_filter, plant_code, selected_division = get_plant_division_filter(request)
    if plant_code is None:
        return redirect("select_plant")

    tray_filter = apply_division_filter(plant_filter, plant_code, selected_division)
    tray_types = TrayTypeMaster.objects.filter(**tray_filter, is_active=True).order_by(
        "tray_type"
    )
    stock_locations = StockLocation.objects.filter(
        **tray_filter, is_active=True
    ).order_by("location_name")

    if request.method == "POST":
        date_raw = request.POST.get("date")
        tray_type_id = request.POST.get("tray_type")
        opening_qty = request.POST.get("opening_qty", "").strip()
        issued_qty = request.POST.get("issued_qty", "").strip()
        received_qty = request.POST.get("received_qty", "").strip()
        closing_qty = request.POST.get("closing_qty", "").strip()
        issued_location_id = request.POST.get("issued_location")

        try:
            record_date = datetime.strptime(date_raw, "%Y-%m-%d").date()
        except (ValueError, TypeError):
            CreateLog(request, "ERROR", f"StockWise add: invalid date '{date_raw}'")
            messages.error(request, "Invalid date format. Use YYYY-MM-DD.")
            return redirect("add_stock_wise_tray")

        try:
            opening = int(opening_qty)
            issued = int(issued_qty)
            received = int(received_qty)
            closing = int(closing_qty)
        except (TypeError, ValueError):
            CreateLog(request, "ERROR", "StockWise add: invalid quantity values")
            messages.error(request, "All quantities must be valid integers.")
            return redirect("add_stock_wise_tray")

        if any(v < 0 for v in [opening, issued, received, closing]):
            CreateLog(request, "ERROR", "StockWise add: negative quantity")
            messages.error(request, "Quantities cannot be negative.")
            return redirect("add_stock_wise_tray")

        if plant_code == "123" and not selected_division:
            messages.error(request, "Please select a division.")
            return redirect("select_plant")

        plant, division = get_plant_division_objects(plant_code, selected_division)

        tray_type_obj = (
            TrayTypeMaster.objects.filter(id=tray_type_id).first()
            if tray_type_id
            else None
        )
        issued_location_obj = (
            StockLocation.objects.filter(id=issued_location_id).first()
            if issued_location_id
            else None
        )

        StoreWiseTraystock.objects.create(
            plant=plant,
            division=division,
            date=record_date,
            tray_type=tray_type_obj,
            opening_qty=opening,
            issued_qty=issued,
            received_qty=received,
            closing_qty=closing,
            issued_location=issued_location_obj,
        )

        CreateLog(
            request,
            "INFO",
            f"Stock Wise Tray ADDED: type={tray_type_obj}, date={record_date}",
        )
        messages.success(request, "Stock Wise Tray added successfully!")
        return redirect("add_stock_wise_tray")

    return render(
        request,
        "tray_calibration/add_stock_wise_tray.html",
        {
            "page_title": "Stock Wise Tray",
            "tray_types": tray_types,
            "stock_locations": stock_locations,
        },
    )
