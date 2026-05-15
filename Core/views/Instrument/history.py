"""Django views for instrument calibration management"""

from django.shortcuts import render, redirect, get_object_or_404


from django.contrib.auth.decorators import login_required

from django.contrib.auth import logout

from Accounts.models import Employee


from ...models.extra import AssetLogs
from ...models.instruments import (
    Instrument,
    CalibrationRecord,
    InstrumentIssue,
    Vendordetails,
)

READ_ONLY_ROLES = ["1"]


@login_required(login_url="signin")
def instrument_history(request, inst_id):
    """View to display the calibration history of a specific instrument."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role in ["2", "4b"]:
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
            plant_code = selected_plant
        else:
            plant_filter = {"plant": employee.plant}
            plant_code = employee.plant.code

        # ---------- Division Logic ----------
        if plant_code == "123":

            if user_role == "2":
                selected_division = request.session.get("selected_division")
            else:
                selected_division = employee.division.code

        else:
            selected_division = None

        instrument_filter = plant_filter.copy()

        if plant_code == "123" and selected_division:
            instrument_filter["division__code"] = selected_division
        instrument = get_object_or_404(Instrument, id=inst_id)
        history = (
            instrument.calibrationrecord_set.all()
            .filter(**instrument_filter)
            .order_by("-date")
            .prefetch_related("master_details_list")
        )

        return render(
            request,
            "instrumentcalib/history.html",
            {
                "instrument": instrument,
                "history": history,
                "page_title": "Instrument Calibration",
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


@login_required(login_url="signin")
def instrument_calibration_history(request, instrument_id):
    """View to display the calibration history of a specific instrument with approval option."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role in ["2", "4b"]:
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
            plant_code = selected_plant
        else:
            plant_filter = {"plant": employee.plant}
            plant_code = employee.plant.code

        # ---------- Division Logic ----------
        if plant_code == "123":

            if user_role == "2":
                selected_division = request.session.get("selected_division")
            else:
                selected_division = employee.division.code

        else:
            selected_division = None

        instrument_filter = plant_filter.copy()

        if plant_code == "123" and selected_division:
            instrument_filter["division__code"] = selected_division
        records = (
            CalibrationRecord.objects.select_related("instrument")
            .filter(instrument_id=instrument_id, **instrument_filter)
            .order_by("-date", "-id")
        )

        instrument = Instrument.objects.get(id=instrument_id)

        return render(
            request,
            "instrumentcalib/calibration_approve_history.html",
            {
                "records": records,
                "instrument": instrument,
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to add_username")
    return redirect("signin")


@login_required(login_url="signin")
def instrument_tracking_history(request, instrument_id):
    """View to display the tracking history of a specific instrument."""

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    allowed_roles = ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]

    if user_role in allowed_roles:

        # ---------- Plant Filter ----------
        if user_role in ["2", "4b"]:

            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
            plant_code = selected_plant

        else:
            plant_filter = {"plant": employee.plant}
            plant_code = employee.plant.code

        # ---------- Division Filter ----------
        instrument_filter = plant_filter.copy()

        if plant_code == "123":

            if user_role == "2":
                selected_division = request.session.get("selected_division")
            else:
                selected_division = employee.division.code

            if selected_division:
                instrument_filter["division__code"] = selected_division

        # ---------- Instrument Filter ----------
        # instrument_id from URL is UUID
        instrument_filter["instrument_id"] = instrument_id

        # ---------- Fetch History ----------
        history = (
            InstrumentIssue.objects.filter(request__instrument_id=instrument_id)
            .select_related(
                "instrument",
                "request",
                "received_by",
            )
            .order_by("-issue_date")
        )
        vendors = Vendordetails.objects.filter(**plant_filter).order_by("vendor_code")

        print("History Count:", history.count())
        print(history)

        return render(
            request,
            "instrumentcalib/tracking_history.html",
            {
                "history": history,
                "vendors": vendors,
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to instrument_tracking_history")

    return redirect("signin")
