"""Views for Tray Calibration master CRUD (add / edit / delete / list)."""

import unicodedata
from datetime import datetime

from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from Accounts.models import Employee
from Core.models.extra import AssetLogs
from Core.models.tray_calibration import (TrayCalibration, TrayLocationMaster,
                                          TrayTypeMaster)
from Core.utils.createLog import CreateLog

from .utils import (ALLOWED_ROLES, READ_ONLY_ROLES, apply_division_filter,
                    get_plant_division_filter, get_plant_division_objects)

# ─────────────────────────────────────────────────────────────────────────────
# List
# ─────────────────────────────────────────────────────────────────────────────


@login_required(login_url="signin")
def tray_calibration_list(request):
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id

    if user_role not in ALLOWED_ROLES:
        AssetLogs.log(request, "2", "Unauthorized access to tray_calibration_list")
        CreateLog(request, "ERROR", "Unauthorized access to tray_calibration_list")
        logout(request)
        return redirect("signin")

    _, plant_filter, plant_code, selected_division = get_plant_division_filter(request)
    if plant_code is None:
        return redirect("select_plant")

    tray_filter = apply_division_filter(plant_filter, plant_code, selected_division)

    trays = (
        TrayCalibration.objects.filter(**tray_filter)
        .select_related(
            "tray_type",
            "tray_issued_location",
            "plant",
            "division",
        )
        .order_by("-created_at")
    )

    from datetime import date, timedelta

    today = date.today()
    due_soon_limit = today + timedelta(days=10)

    tray_data = []
    for t in trays:
        # Calculate status based on next_cleaning_date
        next_date = t.next_cleaning_date
        if not next_date:
            status = "NO PLAN"
        elif next_date < today:
            status = "OVERDUE"
        elif today <= next_date <= due_soon_limit:
            status = "DUE SOON"
        else:
            status = "SCHEDULED"

        tray_data.append(
            {
                "id": str(t.id),
                "tray_no": t.tray_no,
                "tray_part_no": t.tray_part_no,
                "purchase_date": t.purchase_date,
                "last_cleaning_date": t.last_cleaning_date,
                "tray_calibration_frequency": t.tray_calibration_frequency,
                "tray_calibration_unit": t.tray_calibration_unit,
                "next_cleaning_date": t.next_cleaning_date,
                "tray_weight_kg": float(t.tray_weight_kg) if t.tray_weight_kg else None,
                "tray_type_name": t.tray_type.tray_type if t.tray_type else "",
                "location_name": (
                    t.tray_issued_location.location_name
                    if t.tray_issued_location
                    else ""
                ),
                "status": status,
            }
        )

    # For the dropdown filters in the template
    def normalize_str(s):
        if not s:
            return ""
        # Normalize unicode characters
        s = unicodedata.normalize("NFKC", str(s))
        # Replace all whitespace (including non-breaking spaces) with standard space
        s = " ".join(s.split())
        return s.strip()

    tray_types = sorted(
        list(
            set(
                normalize_str(t)
                for t in TrayCalibration.objects.filter(**tray_filter).values_list(
                    "tray_type__tray_type", flat=True
                )
                if t
            )
        )
    )
    locations = sorted(
        list(
            set(
                normalize_str(l)
                for l in TrayCalibration.objects.filter(**tray_filter).values_list(
                    "tray_issued_location__location_name", flat=True
                )
                if l
            )
        )
    )

    return render(
        request,
        "tray_calibration/tray_calibration_list.html",
        {
            "page_title": "Tray Calibration",
            "tray_data": tray_data,  # For JavaScript
            "user_role": user_role,
            "tray_types": tray_types,
            "locations": locations,
        },
    )


# ─────────────────────────────────────────────────────────────────────────────
# Add
# ─────────────────────────────────────────────────────────────────────────────


@login_required(login_url="signin")
def add_tray_calibration(request):
    """Add a new tray calibration master record."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id

    if user_role not in ALLOWED_ROLES:
        AssetLogs.log(request, "2", "Unauthorized access to add_tray_calibration")
        CreateLog(request, "ERROR", "Unauthorized access to add_tray_calibration")
        logout(request)
        return redirect("signin")

    _, plant_filter, plant_code, selected_division = get_plant_division_filter(request)
    if plant_code is None:
        return redirect("select_plant")

    tray_filter = apply_division_filter(plant_filter, plant_code, selected_division)
    tray_types = TrayTypeMaster.objects.filter(**tray_filter, is_active=True).order_by(
        "tray_type"
    )
    locations = TrayLocationMaster.objects.filter(
        **tray_filter, is_active=True
    ).order_by("location_name")

    if request.method == "POST":
        tray_no = request.POST.get("tray_no", "").strip()
        tray_part_no = request.POST.get("tray_part_no", "").strip()
        tray_type_id = request.POST.get("tray_type")
        purchase_date_raw = request.POST.get("purchase_date")
        last_cleaning_date_raw = request.POST.get("last_cleaning_date")
        frequency_raw = request.POST.get("frequency")
        unit = request.POST.get("cleaning_unit")
        location_id = request.POST.get("tray_issued_location")
        tray_weight_kg = request.POST.get("tray_weight_kg", "").strip()
        tray_dimension = request.POST.get("tray_dimension", "").strip() or None
        tray_photo = request.FILES.get("tray_photo")
        # ── Frequency validation ──────────────────────────────────────────
        try:
            frequency = int(frequency_raw)
        except (TypeError, ValueError):
            CreateLog(
                request, "ERROR", f"Tray add: invalid frequency '{frequency_raw}'"
            )
            messages.error(request, "Invalid frequency value.")
            return redirect("add_tray_calibration")

        if unit == "days" and frequency > 365:
            CreateLog(
                request, "ERROR", f"Tray add: freq Days > 365 (value={frequency})"
            )
            messages.error(request, "For Days, maximum allowed frequency is 365.")
            return redirect("add_tray_calibration")

        if unit == "months" and frequency > 12:
            CreateLog(
                request, "ERROR", f"Tray add: freq Months > 12 (value={frequency})"
            )
            messages.error(request, "For Months, maximum allowed frequency is 12.")
            return redirect("add_tray_calibration")

        if unit == "years" and frequency > 1:
            CreateLog(request, "ERROR", f"Tray add: freq Years > 1 (value={frequency})")
            messages.error(request, "For Years, maximum allowed frequency is 1.")
            return redirect("add_tray_calibration")

        # ── Duplicate check ───────────────────────────────────────────────
        if TrayCalibration.objects.filter(
            tray_no=tray_no.upper(), **tray_filter
        ).exists():
            CreateLog(request, "ERROR", f"Tray add: duplicate Tray No '{tray_no}'")
            messages.error(request, "Tray No already exists!")
            return redirect("add_tray_calibration")

        # ── Date parsing ──────────────────────────────────────────────────
        try:
            purchase_date = datetime.strptime(purchase_date_raw, "%Y-%m-%d").date()
            last_cleaning_date = datetime.strptime(
                last_cleaning_date_raw, "%Y-%m-%d"
            ).date()
        except (ValueError, TypeError) as exc:
            CreateLog(request, "ERROR", f"Tray add: invalid date — {exc}")
            messages.error(request, "Invalid date format. Use YYYY-MM-DD.")
            return redirect("add_tray_calibration")

        if plant_code == "123" and not selected_division:
            messages.error(request, "Please select a division.")
            return redirect("select_plant")

        plant, division = get_plant_division_objects(plant_code, selected_division)

        tray_type_obj = (
            TrayTypeMaster.objects.filter(id=tray_type_id).first()
            if tray_type_id
            else None
        )
        location_obj = (
            TrayLocationMaster.objects.filter(id=location_id).first()
            if location_id
            else None
        )

        tray = TrayCalibration.objects.create(
            plant=plant,
            division=division,
            tray_type=tray_type_obj,
            tray_no=tray_no.upper(),
            tray_part_no=tray_part_no.upper() if tray_part_no else None,
            purchase_date=purchase_date,
            last_cleaning_date=last_cleaning_date,
            tray_calibration_frequency=frequency,
            tray_calibration_unit=unit,
            tray_issued_location=location_obj,
            tray_weight_kg=tray_weight_kg if tray_weight_kg else None,
            tray_dimension=tray_dimension if tray_dimension else None,
            tray_photo=tray_photo,
        )
        CreateLog(
            request,
            "INFO",
            f"Tray Calibration ADDED: tray_no={tray.tray_no}, type={tray.tray_type}, plant={plant.code}",
        )
        messages.success(request, "Tray Calibration added successfully!")
        return redirect("add_tray_calibration")

    return render(
        request,
        "tray_calibration/add_tray_calibration.html",
        {
            "page_title": "Tray Calibration",
            "tray_types": tray_types,
            "locations": locations,
        },
    )


# ─────────────────────────────────────────────────────────────────────────────
# Edit
# ─────────────────────────────────────────────────────────────────────────────


@login_required(login_url="signin")
def edit_tray_calibration(request, tray_id):
    """Edit an existing tray calibration master record."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id

    if user_role not in ALLOWED_ROLES:
        AssetLogs.log(request, "2", "Unauthorized access to edit_tray_calibration")
        CreateLog(request, "ERROR", "Unauthorized access to edit_tray_calibration")
        logout(request)
        return redirect("signin")

    _, plant_filter, plant_code, selected_division = get_plant_division_filter(request)
    if plant_code is None:
        return redirect("select_plant")

    tray_filter = apply_division_filter(plant_filter, plant_code, selected_division)
    tray = get_object_or_404(TrayCalibration, id=tray_id)
    tray_types = TrayTypeMaster.objects.filter(**tray_filter, is_active=True).order_by(
        "tray_type"
    )
    locations = TrayLocationMaster.objects.filter(
        **tray_filter, is_active=True
    ).order_by("location_name")

    if request.method == "POST":
        new_tray_no = request.POST.get("tray_no", "").strip()

        # ── Duplicate check (exclude self) ────────────────────────────────
        if (
            TrayCalibration.objects.filter(tray_no=new_tray_no.upper(), **tray_filter)
            .exclude(id=tray.id)
            .exists()
        ):
            CreateLog(
                request,
                "ERROR",
                f"Tray edit: duplicate tray_no='{new_tray_no}', id={tray_id}",
            )
            messages.error(request, "Tray No already exists!")
            return redirect("edit_tray_calibration", tray_id=tray.id)

        old_tray_no = tray.tray_no
        tray_type_id = request.POST.get("tray_type")
        location_id = request.POST.get("tray_issued_location")

        tray.tray_no = new_tray_no.upper()
        tray.tray_part_no = request.POST.get("tray_part_no", "").strip().upper() or None
        tray.tray_type = (
            TrayTypeMaster.objects.filter(id=tray_type_id).first()
            if tray_type_id
            else None
        )
        tray.purchase_date = request.POST.get("purchase_date")
        tray.last_cleaning_date = request.POST.get("last_cleaning_date")
        tray.tray_calibration_frequency = int(request.POST.get("frequency"))
        tray.tray_calibration_unit = request.POST.get("cleaning_unit")
        tray.tray_issued_location = (
            TrayLocationMaster.objects.filter(id=location_id).first()
            if location_id
            else None
        )
        weight = request.POST.get("tray_weight_kg", "").strip()
        tray.tray_weight_kg = weight if weight else None
        tray.tray_dimension = request.POST.get("tray_dimension", "").strip() or None
        if "tray_photo" in request.FILES:
            tray.tray_photo = request.FILES["tray_photo"]
        tray.save()

        CreateLog(
            request,
            "INFO",
            f"Tray Calibration UPDATED: '{old_tray_no}' → '{tray.tray_no}', id={tray_id}",
        )
        messages.success(request, "Tray Calibration updated successfully!")
        return redirect("tray_calibration_list")

    return render(
        request,
        "tray_calibration/edit_tray_calibration.html",
        {
            "tray": tray,
            "tray_types": tray_types,
            "locations": locations,
            "page_title": "Tray Calibration",
        },
    )


# ─────────────────────────────────────────────────────────────────────────────
# Delete
# ─────────────────────────────────────────────────────────────────────────────


@login_required(login_url="signin")
def delete_tray_calibration(request, tray_id):
    """Delete a tray calibration master record (POST only)."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id

    if user_role in READ_ONLY_ROLES:
        CreateLog(request, "ERROR", f"Tray delete denied (read-only): id={tray_id}")
        messages.error(request, "Permission denied.")
        return redirect("tray_calibration_list")

    if user_role not in ALLOWED_ROLES:
        AssetLogs.log(request, "2", "Unauthorized access to delete_tray_calibration")
        CreateLog(request, "ERROR", "Unauthorized access to delete_tray_calibration")
        logout(request)
        return redirect("signin")

    tray = get_object_or_404(TrayCalibration, id=tray_id)
    if request.method == "POST":
        tray_no = tray.tray_no
        tray.delete()
        CreateLog(
            request,
            "INFO",
            f"Tray Calibration DELETED: tray_no={tray_no}, id={tray_id}",
        )
        messages.success(request, "Tray Calibration deleted successfully!")
    return redirect("tray_calibration_list")


# ─────────────────────────────────────────────────────────────────────────────
# AJAX duplicate check
# ─────────────────────────────────────────────────────────────────────────────


@login_required(login_url="signin")
def check_tray_no(request):
    """AJAX GET — check if a tray_no already exists for the current plant."""
    employee = Employee.objects.get(employee_code=request.user)
    tray_no = request.GET.get("tray_no", "").strip().upper()
    exists = TrayCalibration.objects.filter(
        tray_no=tray_no, plant=employee.plant
    ).exists()
    return JsonResponse({"exists": exists})
