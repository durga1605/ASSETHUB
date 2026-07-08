"""Views for displaying completed tray calibration records."""

import unicodedata

from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from Accounts.models import Employee
from Core.models.extra import AssetLogs
from Core.models.tray_calibration import TrayCleaningRecord

from .utils import ALLOWED_ROLES, apply_division_filter, get_plant_division_filter


@login_required(login_url="signin")
def completed_tray_calibrations(request):
    """View to display all PASS calibration records for trays."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:

        _, plant_filter, plant_code, selected_division = get_plant_division_filter(
            request
        )

        if plant_code is None:
            return redirect("select_plant")

        calibration_filter = apply_division_filter(
            plant_filter, plant_code, selected_division
        )

        if plant_code == "123" and selected_division:
            calibration_filter["division__code"] = selected_division

        from Core.models.tray_calibration import TrayCalibration

        # Create a filter for TrayCalibration by prefixing keys with cleaning_records__
        tray_filter = {
            f"cleaning_records__{k}": v for k, v in calibration_filter.items()
        }

        # Get unique trays that have at least one cleaning record (filtering by plant/division/etc via tray_filter)
        # We use TrayCalibration as the base to ensure uniqueness per tray
        trays = (
            TrayCalibration.objects.filter(**tray_filter)
            .distinct()
            .select_related("tray_type", "tray_issued_location")
        )

        # To avoid N+1, we'll attach the latest record to each tray object in the view
        # This is a bit hacky for Django but efficient for this use case
        for tray in trays:
            tray.latest_record = tray.cleaning_records.order_by(
                "-calibration_date", "-id"
            ).first()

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
            "tray_calibration/completed_calibrations.html",
            {
                "trays": trays,
                "tray_types": tray_types,
                "locations": locations,
                "page_title": "Completed Tray Calibrations",
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to completed_tray_calibrations")
    logout(request)
    return redirect("signin")
