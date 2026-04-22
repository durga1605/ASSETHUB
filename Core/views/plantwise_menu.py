"""Django views for plant-wise menu configuration."""

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.contrib import messages

from Accounts.models import Plant
from Core.models.extra import MenuMaster, PlantMenuPermission


@login_required
def plant_menu_config(request):
    """View to manage plant-wise menu permissions, allowing selection of menus for each plant."""

    plants = Plant.objects.all()
    menus = MenuMaster.objects.all()

    selected_plant = None
    selected_menu_ids = []

    # SAVE
    if request.method == "POST":
        plant_code = request.POST.get("plant")
        selected_menu_ids = request.POST.getlist("menus")

        selected_plant = Plant.objects.get(code=plant_code)

        PlantMenuPermission.objects.filter(plant=selected_plant).delete()

        for m in selected_menu_ids:
            PlantMenuPermission.objects.create(plant=selected_plant, menu_id=m)

        messages.success(request, "Menu configuration saved successfully!")

        return redirect(f"/plant-menu-config/?plant={plant_code}")

    # LOAD SELECTED PLANT MENUS
    plant_code = request.GET.get("plant")
    if plant_code:
        selected_plant = Plant.objects.get(code=plant_code)

        selected_menu_ids = list(
            PlantMenuPermission.objects.filter(plant=selected_plant).values_list(
                "menu_id", flat=True
            )
        )

    context = {
        "plants": plants,
        "menus": menus,
        "selected_plant": selected_plant,
        "selected_menu_ids": selected_menu_ids,
    }

    return render(request, "select_plant/select_plantwise_menu.html", context)
