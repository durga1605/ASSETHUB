"""Views for managing metallurgy instrument master."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from Accounts.models import Division, Employee, Plant
from Core.models.extra import AssetLogs
from Core.models.metallurgy import MetallurgyInstrument

READ_ONLY_ROLES = ["1"]


@login_required(login_url="signin")
def instrument_master_view(request, id=None):
    """View to manage metallurgy instrument master."""

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role not in [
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
    ]:
        AssetLogs.log(request, "2", "Unauthorized access to Instrument Master")
        return redirect("signin")

    # ---------------- Plant ----------------
    if user_role in ["2", "4b"]:

        if not selected_plant:
            return redirect("select_plant")

        plant_filter = {"plant__code": selected_plant}
        plant_code = selected_plant

    else:

        plant_filter = {"plant": employee.plant}
        plant_code = employee.plant.code

    # ---------------- Division ----------------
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

    plant = Plant.objects.get(code=plant_code)

    division = None
    if plant_code == "123":
        division = Division.objects.get(code=selected_division)

    # ---------------- Edit ----------------
    edit_instrument = None

    if id:
        edit_instrument = get_object_or_404(
            MetallurgyInstrument,
            id=id,
            **instrument_filter,
        )

    # ---------------- Save ----------------
    if request.method == "POST":

        instrument_id = request.POST.get("instrument_id", "").strip().upper()
        description = request.POST.get("description", "").strip()
        make_model = request.POST.get("make_model", "").strip()
        instrument_db_id = request.POST.get("instrument_id_pk")

        if instrument_db_id:

            instrument = get_object_or_404(
                MetallurgyInstrument,
                id=instrument_db_id,
                **instrument_filter,
            )

            duplicate = MetallurgyInstrument.objects.filter(
                instrument_id=instrument_id,
                **instrument_filter,
            ).exclude(id=instrument_db_id)

            if duplicate.exists():
                messages.error(request, "Instrument ID already exists.")
                return redirect(
                    "edit_metallurgy_instrument",
                    id=instrument_db_id,
                )

            instrument.instrument_id = instrument_id
            instrument.description = description
            instrument.make_model = make_model
            instrument.plant = plant
            instrument.division = division
            instrument.save()

            messages.success(request, "Instrument updated successfully.")
            return redirect("metallurgy_instrument_master")

        duplicate = MetallurgyInstrument.objects.filter(
            instrument_id=instrument_id,
            **instrument_filter,
        )

        if duplicate.exists():
            messages.error(request, "Instrument ID already exists.")
            return redirect("metallurgy_instrument_master")

        MetallurgyInstrument.objects.create(
            instrument_id=instrument_id,
            description=description,
            make_model=make_model,
            plant=plant,
            division=division,
        )

        messages.success(request, "Instrument added successfully.")
        return redirect("metallurgy_instrument_master")

    instruments = MetallurgyInstrument.objects.filter(**instrument_filter).order_by(
        "-created_at"
    )

    return render(
        request,
        "metallurgy/instrument_master.html",
        {
            "instruments": instruments,
            "edit_instrument": edit_instrument,
        },
    )


@login_required(login_url="signin")
@require_POST
def delete_instrument(request, id):
    """Delete metallurgy instrument."""

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["2", "4b"]:

        if not selected_plant:
            return redirect("select_plant")

        instrument_filter = {"plant__code": selected_plant}
        plant_code = selected_plant

    else:

        instrument_filter = {"plant": employee.plant}
        plant_code = employee.plant.code

    if plant_code == "123":

        if user_role == "2":
            selected_division = request.session.get("selected_division")
        else:
            selected_division = employee.division.code

        instrument_filter["division__code"] = selected_division

    instrument = get_object_or_404(
        MetallurgyInstrument,
        id=id,
        **instrument_filter,
    )

    instrument.delete()

    messages.success(request, "Instrument deleted successfully.")

    return redirect("metallurgy_instrument_master")
