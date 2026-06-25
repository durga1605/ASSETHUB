from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from Core.models.metallurgy import MetallurgyInstrument


def instrument_master_view(request):
    """View to manage metallurgy instrument master."""
    edit_instrument = None

    if request.method == "POST":
        instrument_id = request.POST.get("instrument_id", "").strip().upper()
        description = request.POST.get("description", "").strip()
        make_model = request.POST.get("make_model", "").strip()
        inst_id_pk = request.POST.get("instrument_id_pk")

        if inst_id_pk:
            # Update existing instrument
            instrument = get_object_or_404(MetallurgyInstrument, pk=inst_id_pk)

            # Check duplicate Instrument ID (excluding current record)
            if (
                MetallurgyInstrument.objects.filter(instrument_id=instrument_id)
                .exclude(pk=inst_id_pk)
                .exists()
            ):
                messages.error(request, "Instrument ID already exists.")
                return redirect(f"{request.path}?edit_id={inst_id_pk}")

            instrument.instrument_id = instrument_id
            instrument.description = description
            instrument.make_model = make_model
            instrument.save()

            messages.success(request, "Instrument updated successfully.")

        else:
            # Check duplicate Instrument ID
            if MetallurgyInstrument.objects.filter(
                instrument_id=instrument_id
            ).exists():
                messages.error(request, "Instrument ID already exists.")
                return redirect("metallurgy_instrument_master")

            # Create new instrument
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

    # Edit mode
    inst_id_edit = request.GET.get("edit_id")
    if inst_id_edit:
        edit_instrument = get_object_or_404(
            MetallurgyInstrument,
            pk=inst_id_edit,
        )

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
def delete_instrument(request, pk):
    """View to delete a metallurgy instrument."""
    instrument = get_object_or_404(MetallurgyInstrument, pk=pk)
    instrument.delete()
    messages.success(request, "Instrument deleted successfully.")
    return redirect("metallurgy_instrument_master")
