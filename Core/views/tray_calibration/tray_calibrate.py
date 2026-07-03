"""Views for recording tray calibration events and viewing history."""

from datetime import datetime

from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from Accounts.models import Employee
from Core.models.extra import AssetLogs
from Core.models.tray_calibration import (
    TrayCalibration,
    TrayCleanedByMaster,
    TrayCleaningRecord,
    TrayLocationMaster,
    TrayStatusMaster,
)

from .utils import (
    ALLOWED_ROLES,
    apply_division_filter,
    get_plant_division_filter,
    get_plant_division_objects,
    log_error,
    log_info,
)

# ─────────────────────────────────────────────────────────────────────────────
# Calibrate Tray
# ─────────────────────────────────────────────────────────────────────────────


@login_required(login_url="signin")
def calibrate_tray(request, tray_id):
    """Record a tray calibration/cleaning event for a specific tray."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id

    if user_role not in ALLOWED_ROLES:
        AssetLogs.log(request, "2", "Unauthorized access to calibrate_tray")
        log_error(request, "Unauthorized access to calibrate_tray")
        logout(request)
        return redirect("signin")

    _, plant_filter, plant_code, selected_division = get_plant_division_filter(request)
    if plant_code is None:
        return redirect("select_plant")

    tray_filter = apply_division_filter(plant_filter, plant_code, selected_division)
    tray = get_object_or_404(TrayCalibration, id=tray_id)

    cleaned_by_qs = TrayCleanedByMaster.objects.filter(
        **tray_filter, is_active=True
    ).order_by("name")
    locations = TrayLocationMaster.objects.filter(
        **tray_filter, is_active=True
    ).order_by("location_name")
    statuses = TrayStatusMaster.objects.filter(**tray_filter, is_active=True).order_by(
        "status_name"
    )

    if request.method == "POST":
        calibration_date = request.POST.get("calibration_date")
        cleaned_by_id = request.POST.get("cleaned_by")
        location_id = request.POST.get("issued_location")
        status_id = request.POST.get("status")
        comments = request.POST.get("comments", "").strip()
        certificate = request.FILES.get("certificate")

        # ── Duplicate date guard ──────────────────────────────────────────
        if TrayCleaningRecord.objects.filter(
            tray=tray, calibration_date=calibration_date
        ).exists():
            log_error(
                request,
                f"Tray calibrate: duplicate record "
                f"Tray={tray.tray_no} on date={calibration_date}",
            )
            messages.error(
                request,
                f"{tray.tray_no} already has a calibration record on {calibration_date}.",
            )
            return redirect("calibrate_tray", tray_id=tray.id)

        # ── File size guard (7 MB) ────────────────────────────────────────
        if certificate and certificate.size > 7 * 1024 * 1024:
            log_error(
                request,
                f"Tray calibrate: certificate > 7MB for Tray={tray.tray_no}, "
                f"file={certificate.name}, size={certificate.size}",
            )
            messages.error(request, "Certificate / Report file must not exceed 7 MB.")
            return redirect("calibrate_tray", tray_id=tray.id)

        if plant_code == "123" and not selected_division:
            messages.error(request, "Please select a division.")
            return redirect("select_plant")

        plant, division = get_plant_division_objects(plant_code, selected_division)

        cleaned_by_obj = (
            TrayCleanedByMaster.objects.filter(id=cleaned_by_id).first()
            if cleaned_by_id
            else None
        )
        location_obj = (
            TrayLocationMaster.objects.filter(id=location_id).first()
            if location_id
            else None
        )
        status_obj = (
            TrayStatusMaster.objects.filter(id=status_id).first() if status_id else None
        )
        calibration_date = datetime.strptime(
            request.POST.get("calibration_date"),
            "%Y-%m-%d",
        ).date()
        record = TrayCleaningRecord.objects.create(
            plant=plant,
            division=division,
            tray=tray,
            cleaned_by=cleaned_by_obj,
            issued_location=location_obj,
            calibration_date=calibration_date,
            status=status_obj,
            comments=comments.upper() if comments else None,
            certificate=certificate,
        )

        log_info(
            request,
            f"Tray Calibration RECORDED: Tray={tray.tray_no}, "
            f"Date={calibration_date}, "
            f"Status={status_obj.status_name if status_obj else 'N/A'}, "
            f"CalibBy={cleaned_by_obj.name if cleaned_by_obj else 'N/A'}, "
            f"RecordId={record.id}",
        )
        messages.success(request, "Tray calibration recorded successfully!")
        return redirect("tray_cleaning_history", tray_id=tray.id)

    return render(
        request,
        "tray_calibration/calibrate_tray.html",
        {
            "tray": tray,
            "cleaned_by_list": cleaned_by_qs,
            "locations": locations,
            "statuses": statuses,
            "page_title": "Tray Calibration",
        },
    )


# ─────────────────────────────────────────────────────────────────────────────
# Cleaning History
# ─────────────────────────────────────────────────────────────────────────────


@login_required(login_url="signin")
def tray_cleaning_history(request, tray_id):
    """View the calibration/cleaning history for a specific tray."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id

    if user_role not in ALLOWED_ROLES:
        AssetLogs.log(request, "2", "Unauthorized access to tray_cleaning_history")
        log_error(request, "Unauthorized access to tray_cleaning_history")
        logout(request)
        return redirect("signin")

    tray = get_object_or_404(TrayCalibration, id=tray_id)
    records = (
        TrayCleaningRecord.objects.filter(tray=tray)
        .select_related("cleaned_by", "issued_location", "status")
        .order_by("-calibration_date")
    )

    return render(
        request,
        "tray_calibration/tray_cleaning_history.html",
        {
            "tray": tray,
            "records": records,
            "page_title": "Tray Calibration",
        },
    )
