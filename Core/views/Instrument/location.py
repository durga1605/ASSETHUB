"""Views for managing locations in the instrument calibration"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required

from Core.utils.createLog import CreateLog
from Accounts.models import Division, Employee, Plant
from ...models.extra import AssetLogs
from ...models.instruments import (
    LocationMaster,
)

READ_ONLY_ROLES = ["1"]


@login_required(login_url="signin")
def add_location(request):
    """View to add new locations, with validation"""

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:

        if user_role in ["2", "4b"]:
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
            plant_code = selected_plant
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

        if request.method == "POST":

            location_names = request.POST.getlist("location_name[]")

            if not location_names:
                # Log validation error
                try:
                    CreateLog(
                        request,
                        "ERROR",
                        "No location name provided while adding location",
                    )
                except Exception as e:
                    CreateLog(request, "ERROR", str(e))
                messages.error(request, "At least one location name is required.")
                return redirect("add_location")

            plant = Plant.objects.get(code=plant_code)

            division = None
            if plant_code == "123":
                division = Division.objects.get(code=selected_division)

            for name in location_names:

                name = name.strip().upper()

                if not name:
                    continue

                if LocationMaster.objects.filter(
                    location_name=name, **instrument_filter
                ).exists():
                    # Log duplicate error
                    try:
                        CreateLog(
                            request,
                            "ERROR",
                            f"Duplicate location: {name}",
                        )
                    except Exception as e:
                        CreateLog(request, "ERROR", str(e))
                    messages.error(request, f"Location '{name}' already exists.")
                    return redirect("add_location")

                LocationMaster.objects.create(
                    location_name=name,
                    plant=plant,
                    division=division,
                )

                # Log location creation
                try:
                    CreateLog(
                        request,
                        "INFO",
                        f"Location added: {name}",
                    )
                except Exception as e:
                    CreateLog(request, "ERROR", str(e))

            messages.success(request, "Location(s) added successfully.")
            return redirect("add_location")

        locations = LocationMaster.objects.filter(**instrument_filter).order_by(
            "location_name"
        )

        return render(
            request,
            "instrumentcalib/add_location.html",
            {
                "page_title": "Location Master",
                "locations": locations,
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to add_location")
    return redirect("signin")


@login_required(login_url="signin")
def edit_location(request, pk):
    """View to edit an existing location, with validation"""
    if request.method == "POST":
        employee = Employee.objects.get(employee_code=request.user)

        loc = get_object_or_404(LocationMaster, pk=pk)
        name = request.POST.get("location_name", "").strip().upper()

        if not name:
            return JsonResponse({"error": "Invalid name"}, status=400)

        if (
            LocationMaster.objects.exclude(pk=pk)
            .filter(location_name=name, plant=employee.plant)
            .exists()
        ):
            return JsonResponse({"error": "Already exists"}, status=400)

        loc.location_name = name
        loc.save()

        # Log location update
        try:
            CreateLog(
                request,
                "INFO",
                f"Location updated: {name}",
            )
        except Exception as e:
            CreateLog(request, "ERROR", str(e))

        return JsonResponse({"success": True})
    return JsonResponse({"error": "Invalid request"}, status=400)


@login_required(login_url="signin")
def delete_location(request, pk):
    """View to delete a location, with logging of the deletion action."""
    if request.method == "POST":
        loc = get_object_or_404(LocationMaster, pk=pk)
        loc.delete()

        # Log location deletion
        try:
            CreateLog(
                request,
                "INFO",
                f"Location deleted: {loc.location_name}",
            )
        except Exception as e:
            CreateLog(request, "ERROR", str(e))

        return JsonResponse({"success": True})
    return JsonResponse({"error": "Invalid request"}, status=400)
