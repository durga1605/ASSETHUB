"""Views for managing metallurgy instrument master."""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from Core.models.metallurgy import MetallurgyInstrument


def instrument_master_view(request, id=None):
    """View to manage metallurgy instrument master."""
    edit_instrument = None

    # Edit mode
    if id:
        edit_instrument = get_object_or_404(
            MetallurgyInstrument,
            id=id,
        )

    if request.method == "POST":
        instrument_id = request.POST.get("instrument_id", "").strip().upper()
        description = request.POST.get("description", "").strip()
        make_model = request.POST.get("make_model", "").strip()
        instrument_db_id = request.POST.get("instrument_id_pk")

        if instrument_db_id:
            # Update existing instrument
            instrument = get_object_or_404(
                MetallurgyInstrument,
                id=instrument_db_id,
            )

            # Check duplicate Instrument ID (excluding current record)
            if (
                MetallurgyInstrument.objects.filter(instrument_id=instrument_id)
                .exclude(id=instrument_db_id)
                .exists()
            ):
                messages.error(request, "Instrument ID already exists.")
                return redirect(
                    "edit_metallurgy_instrument",
                    id=instrument_db_id,
                )

            instrument.instrument_id = instrument_id
            instrument.description = description
            instrument.make_model = make_model
            instrument.save()

            messages.success(request, "Instrument updated successfully.")
            return redirect("metallurgy_instrument_master")

        # Create new instrument
        if MetallurgyInstrument.objects.filter(instrument_id=instrument_id).exists():
            messages.error(request, "Instrument ID already exists.")
            return redirect("metallurgy_instrument_master")

        MetallurgyInstrument.objects.create(
            instrument_id=instrument_id,
            description=description,
            make_model=make_model,
            plant=request.user.plant if hasattr(request.user, "plant") else None,
            division=(
                request.user.division if hasattr(request.user, "division") else None
            ),
        )

        messages.success(request, "Instrument added successfully.")
        return redirect("metallurgy_instrument_master")

    instruments = MetallurgyInstrument.objects.all().order_by("-created_at")

    context = {
        "instruments": instruments,
        "edit_instrument": edit_instrument,
    }

    return render(
        request,
        "metallurgy/instrument_master.html",
        context,
    )


@require_POST
def delete_instrument(request, id):
    """View to delete a metallurgy instrument."""
    instrument = get_object_or_404(
        MetallurgyInstrument,
        id=id,
    )
    instrument.delete()
    messages.success(request, "Instrument deleted successfully.")
    return redirect("metallurgy_instrument_master")
