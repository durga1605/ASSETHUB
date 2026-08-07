"""Plant Report Prefix"""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from Accounts.models import Plant
from Core.models.extra import PlantReportPrefix


def report_prefix_master(request):
    """Add / Update Plant Report Prefix."""

    if request.method == "POST":

        prefix_id = request.POST.get("prefix_id")
        plant_code = request.POST.get("plant")
        prefix = request.POST.get("prefix").strip().upper()

        plant = get_object_or_404(Plant, code=plant_code)

        if prefix_id:

            obj = get_object_or_404(
                PlantReportPrefix,
                id=prefix_id,
            )

            if (
                PlantReportPrefix.objects.filter(
                    plant=plant,
                )
                .exclude(id=prefix_id)
                .exists()
            ):
                messages.error(request, "Plant already has a prefix.")
                return redirect("report_prefix_master")

            obj.plant = plant
            obj.prefix = prefix
            obj.save()

            messages.success(request, "Updated Successfully")

        else:

            if PlantReportPrefix.objects.filter(
                plant=plant,
            ).exists():
                messages.error(request, "Prefix already exists for this plant.")

            else:

                PlantReportPrefix.objects.create(
                    plant=plant,
                    prefix=prefix,
                )

                messages.success(request, "Added Successfully")

        return redirect("report_prefix_master")

    context = {
        "plants": Plant.objects.all().order_by("name"),
        "prefixes": PlantReportPrefix.objects.select_related("plant"),
    }

    return render(
        request,
        "extras/report_prefix_master.html",
        context,
    )


def delete_report_prefix(request, id):
    """Delete Plant Report Prefix."""
    obj = get_object_or_404(
        PlantReportPrefix,
        id=id,
    )

    obj.delete()

    messages.success(request, "Deleted Successfully")

    return redirect("report_prefix_master")
