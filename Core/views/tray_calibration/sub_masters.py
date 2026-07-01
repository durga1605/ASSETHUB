"""Views for the Tray Master Data page + all sub-master AJAX CRUD APIs.

Sub-masters managed here:
  - TrayTypeMaster
  - TrayLocationMaster
  - TrayCleanedByMaster
  - TrayStatusMaster
"""

import json

from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from Accounts.models import Employee
from Core.models.extra import AssetLogs
from Core.models.tray_calibration import (
    TrayCleanedByMaster,
    TrayLocationMaster,
    TrayStatusMaster,
    TrayTypeMaster,
)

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


# ─── Helper ──────────────────────────────────────────────────────────────────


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


# ─────────────────────────────────────────────────────────────────────────────
# Master Data page
# ─────────────────────────────────────────────────────────────────────────────


@login_required(login_url="signin")
def tray_master_data(request):
    """Render the Tray Master Data page (nav-pills, AJAX CRUD per tab)."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id

    if user_role not in ALLOWED_ROLES:
        AssetLogs.log(request, "2", "Unauthorized access to tray_master_data")
        log_error(request, "Unauthorized access to tray_master_data")
        logout(request)
        return redirect("signin")

    return render(
        request,
        "tray_calibration/tray_master_data.html",
        {"page_title": "Tray Calibration"},
    )


# ─────────────────────────────────────────────────────────────────────────────
# Tray Type AJAX API
# ─────────────────────────────────────────────────────────────────────────────


@login_required(login_url="signin")
def tray_type_list(request):
    """AJAX GET — list tray types for the current plant/division."""
    _, plant_filter, plant_code, selected_division = get_plant_division_filter(request)
    if plant_code is None:
        return JsonResponse([], safe=False)
    tray_filter = apply_division_filter(plant_filter, plant_code, selected_division)
    data = list(
        TrayTypeMaster.objects.filter(**tray_filter).values(
            "id", "tray_type", "is_active"
        )
    )
    for row in data:
        row["id"] = str(row["id"])
    return JsonResponse(data, safe=False)


@login_required(login_url="signin")
@require_POST
def tray_type_create(request):
    """AJAX POST — create a tray type."""
    if _is_read_only(request):
        log_error(request, "Tray Type CREATE denied: read-only role")
        return json_error("Permission denied.", 403)

    payload, err = _parse_json(request)
    if err:
        return err

    name = (payload.get("tray_type") or "").strip().upper()
    if not name:
        return json_error("Tray Type name is required.")

    _, plant_filter, plant_code, selected_division = get_plant_division_filter(request)
    if plant_code is None:
        return json_error("Plant not selected.", 400)

    tray_filter = apply_division_filter(plant_filter, plant_code, selected_division)
    if TrayTypeMaster.objects.filter(tray_type=name, **tray_filter).exists():
        log_error(request, f"Tray Type CREATE duplicate: '{name}'")
        return json_error("Tray Type already exists.")

    plant, division = get_plant_division_objects(plant_code, selected_division)
    obj = TrayTypeMaster.objects.create(plant=plant, division=division, tray_type=name)
    log_info(request, f"Tray Type CREATED: '{name}', Plant={plant_code}")
    return JsonResponse({"id": str(obj.id), "tray_type": obj.tray_type}, status=201)


@login_required(login_url="signin")
@require_POST
def tray_type_update(request):
    """AJAX POST — update a tray type."""
    payload, err = _parse_json(request)
    if err:
        return err

    obj_id = payload.get("id")
    name = (payload.get("tray_type") or "").strip().upper()
    if not obj_id or not name:
        return json_error("id and tray_type required.")

    obj = get_object_or_404(TrayTypeMaster, id=obj_id)
    old_name = obj.tray_type
    obj.tray_type = name
    obj.save()
    log_info(request, f"Tray Type UPDATED: '{old_name}' → '{name}', id={obj_id}")
    return JsonResponse({"id": str(obj.id), "tray_type": obj.tray_type})


@login_required(login_url="signin")
@require_POST
def tray_type_delete(request):
    """AJAX POST — delete a tray type."""
    if _is_read_only(request):
        log_error(request, "Tray Type DELETE denied: read-only role")
        return json_error("Permission denied.", 403)

    payload, err = _parse_json(request)
    if err:
        return err

    obj_id = payload.get("id")
    if not obj_id:
        return json_error("id required.")

    obj = get_object_or_404(TrayTypeMaster, id=obj_id)
    name = obj.tray_type
    obj.delete()
    log_info(request, f"Tray Type DELETED: '{name}', id={obj_id}")
    return JsonResponse({"detail": "Deleted."})


# ─────────────────────────────────────────────────────────────────────────────
# Tray Location AJAX API
# ─────────────────────────────────────────────────────────────────────────────


@login_required(login_url="signin")
def tray_location_list(request):
    """AJAX GET — list tray locations for the current plant/division."""
    _, plant_filter, plant_code, selected_division = get_plant_division_filter(request)
    if plant_code is None:
        return JsonResponse([], safe=False)
    tray_filter = apply_division_filter(plant_filter, plant_code, selected_division)
    data = list(
        TrayLocationMaster.objects.filter(**tray_filter).values(
            "id", "location_name", "is_active"
        )
    )
    for row in data:
        row["id"] = str(row["id"])
    return JsonResponse(data, safe=False)


@login_required(login_url="signin")
@require_POST
def tray_location_create(request):
    """AJAX POST — create a tray location."""
    if _is_read_only(request):
        log_error(request, "Tray Location CREATE denied: read-only role")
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
    if TrayLocationMaster.objects.filter(location_name=name, **tray_filter).exists():
        log_error(request, f"Tray Location CREATE duplicate: '{name}'")
        return json_error("Location already exists.")

    plant, division = get_plant_division_objects(plant_code, selected_division)
    obj = TrayLocationMaster.objects.create(
        plant=plant, division=division, location_name=name
    )
    log_info(request, f"Tray Location CREATED: '{name}', Plant={plant_code}")
    return JsonResponse(
        {"id": str(obj.id), "location_name": obj.location_name}, status=201
    )


@login_required(login_url="signin")
@require_POST
def tray_location_update(request):
    """AJAX POST — update a tray location."""
    payload, err = _parse_json(request)
    if err:
        return err

    obj_id = payload.get("id")
    name = (payload.get("location_name") or "").strip().upper()
    if not obj_id or not name:
        return json_error("id and location_name required.")

    obj = get_object_or_404(TrayLocationMaster, id=obj_id)
    old_name = obj.location_name
    obj.location_name = name
    obj.save()
    log_info(request, f"Tray Location UPDATED: '{old_name}' → '{name}', id={obj_id}")
    return JsonResponse({"id": str(obj.id), "location_name": obj.location_name})


@login_required(login_url="signin")
@require_POST
def tray_location_delete(request):
    """AJAX POST — delete a tray location."""
    if _is_read_only(request):
        log_error(request, "Tray Location DELETE denied: read-only role")
        return json_error("Permission denied.", 403)

    payload, err = _parse_json(request)
    if err:
        return err

    obj_id = payload.get("id")
    if not obj_id:
        return json_error("id required.")

    obj = get_object_or_404(TrayLocationMaster, id=obj_id)
    name = obj.location_name
    obj.delete()
    log_info(request, f"Tray Location DELETED: '{name}', id={obj_id}")
    return JsonResponse({"detail": "Deleted."})


# ─────────────────────────────────────────────────────────────────────────────
# Tray Cleaned By AJAX API
# ─────────────────────────────────────────────────────────────────────────────


@login_required(login_url="signin")
def tray_cleaned_by_list(request):
    """AJAX GET — list calibrated-by names for the current plant/division."""
    _, plant_filter, plant_code, selected_division = get_plant_division_filter(request)
    if plant_code is None:
        return JsonResponse([], safe=False)
    tray_filter = apply_division_filter(plant_filter, plant_code, selected_division)
    data = list(
        TrayCleanedByMaster.objects.filter(**tray_filter).values(
            "id", "name", "is_active"
        )
    )
    for row in data:
        row["id"] = str(row["id"])
    return JsonResponse(data, safe=False)


@login_required(login_url="signin")
@require_POST
def tray_cleaned_by_create(request):
    """AJAX POST — create a calibrated-by name."""
    if _is_read_only(request):
        log_error(request, "Tray Cleaned By CREATE denied: read-only role")
        return json_error("Permission denied.", 403)

    payload, err = _parse_json(request)
    if err:
        return err

    name = (payload.get("name") or "").strip().upper()
    if not name:
        return json_error("Name is required.")

    _, plant_filter, plant_code, selected_division = get_plant_division_filter(request)
    if plant_code is None:
        return json_error("Plant not selected.", 400)

    tray_filter = apply_division_filter(plant_filter, plant_code, selected_division)
    if TrayCleanedByMaster.objects.filter(name=name, **tray_filter).exists():
        log_error(request, f"Tray Cleaned By CREATE duplicate: '{name}'")
        return json_error("Name already exists.")

    plant, division = get_plant_division_objects(plant_code, selected_division)
    obj = TrayCleanedByMaster.objects.create(plant=plant, division=division, name=name)
    log_info(request, f"Tray Cleaned By CREATED: '{name}', Plant={plant_code}")
    return JsonResponse({"id": str(obj.id), "name": obj.name}, status=201)


@login_required(login_url="signin")
@require_POST
def tray_cleaned_by_update(request):
    """AJAX POST — update a calibrated-by name."""
    payload, err = _parse_json(request)
    if err:
        return err

    obj_id = payload.get("id")
    name = (payload.get("name") or "").strip().upper()
    if not obj_id or not name:
        return json_error("id and name required.")

    obj = get_object_or_404(TrayCleanedByMaster, id=obj_id)
    old_name = obj.name
    obj.name = name
    obj.save()
    log_info(request, f"Tray Cleaned By UPDATED: '{old_name}' → '{name}', id={obj_id}")
    return JsonResponse({"id": str(obj.id), "name": obj.name})


@login_required(login_url="signin")
@require_POST
def tray_cleaned_by_delete(request):
    """AJAX POST — delete a calibrated-by name."""
    if _is_read_only(request):
        log_error(request, "Tray Cleaned By DELETE denied: read-only role")
        return json_error("Permission denied.", 403)

    payload, err = _parse_json(request)
    if err:
        return err

    obj_id = payload.get("id")
    if not obj_id:
        return json_error("id required.")

    obj = get_object_or_404(TrayCleanedByMaster, id=obj_id)
    name = obj.name
    obj.delete()
    log_info(request, f"Tray Cleaned By DELETED: '{name}', id={obj_id}")
    return JsonResponse({"detail": "Deleted."})


# ─────────────────────────────────────────────────────────────────────────────
# Tray Status AJAX API
# ─────────────────────────────────────────────────────────────────────────────


@login_required(login_url="signin")
def tray_status_list(request):
    """AJAX GET — list tray statuses for the current plant/division."""
    _, plant_filter, plant_code, selected_division = get_plant_division_filter(request)
    if plant_code is None:
        return JsonResponse([], safe=False)
    tray_filter = apply_division_filter(plant_filter, plant_code, selected_division)
    data = list(
        TrayStatusMaster.objects.filter(**tray_filter).values(
            "id", "status_name", "is_active"
        )
    )
    for row in data:
        row["id"] = str(row["id"])
    return JsonResponse(data, safe=False)


@login_required(login_url="signin")
@require_POST
def tray_status_create(request):
    """AJAX POST — create a tray status."""
    if _is_read_only(request):
        log_error(request, "Tray Status CREATE denied: read-only role")
        return json_error("Permission denied.", 403)

    payload, err = _parse_json(request)
    if err:
        return err

    name = (payload.get("status_name") or "").strip().upper()
    if not name:
        return json_error("Status name is required.")

    _, plant_filter, plant_code, selected_division = get_plant_division_filter(request)
    if plant_code is None:
        return json_error("Plant not selected.", 400)

    tray_filter = apply_division_filter(plant_filter, plant_code, selected_division)
    if TrayStatusMaster.objects.filter(status_name=name, **tray_filter).exists():
        log_error(request, f"Tray Status CREATE duplicate: '{name}'")
        return json_error("Status already exists.")

    plant, division = get_plant_division_objects(plant_code, selected_division)
    obj = TrayStatusMaster.objects.create(
        plant=plant, division=division, status_name=name
    )
    log_info(request, f"Tray Status CREATED: '{name}', Plant={plant_code}")
    return JsonResponse({"id": str(obj.id), "status_name": obj.status_name}, status=201)


@login_required(login_url="signin")
@require_POST
def tray_status_update(request):
    """AJAX POST — update a tray status."""
    payload, err = _parse_json(request)
    if err:
        return err

    obj_id = payload.get("id")
    name = (payload.get("status_name") or "").strip().upper()
    if not obj_id or not name:
        return json_error("id and status_name required.")

    obj = get_object_or_404(TrayStatusMaster, id=obj_id)
    old_name = obj.status_name
    obj.status_name = name
    obj.save()
    log_info(request, f"Tray Status UPDATED: '{old_name}' → '{name}', id={obj_id}")
    return JsonResponse({"id": str(obj.id), "status_name": obj.status_name})


@login_required(login_url="signin")
@require_POST
def tray_status_delete(request):
    """AJAX POST — delete a tray status."""
    if _is_read_only(request):
        log_error(request, "Tray Status DELETE denied: read-only role")
        return json_error("Permission denied.", 403)

    payload, err = _parse_json(request)
    if err:
        return err

    obj_id = payload.get("id")
    if not obj_id:
        return json_error("id required.")

    obj = get_object_or_404(TrayStatusMaster, id=obj_id)
    name = obj.status_name
    obj.delete()
    log_info(request, f"Tray Status DELETED: '{name}', id={obj_id}")
    return JsonResponse({"detail": "Deleted."})
