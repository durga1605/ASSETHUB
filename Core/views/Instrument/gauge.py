"""Views for managing gauge instruments, including adding, editing and logging."""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from Core.utils.createLog import CreateLog
from Accounts.models import Division, Employee, Plant
from ...models.extra import AssetLogs
from ...models.instruments import (
    GaugeMaster,
)


READ_ONLY_ROLES = ["1"]


@login_required(login_url="signin")
def check_gauge_duplicate(request):
    """AJAX view to check duplicate gauge names (same plant/division scope as add_gauge)."""
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role not in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        return JsonResponse({"error": "Unauthorized"}, status=403)

    if user_role in ["2", "4b"]:
        if not selected_plant:
            return JsonResponse({"error": "Select a plant first."}, status=400)
        plant_filter = {"plant__code": selected_plant}
        plant_code = selected_plant
    else:
        if not employee.plant_id:
            return JsonResponse({"error": "No plant assigned to user."}, status=400)
        plant_filter = {"plant": employee.plant}
        plant_code = employee.plant.code

    if plant_code == "123":
        if user_role == "2":
            selected_division = request.session.get("selected_division")
        else:
            selected_division = employee.division.code if employee.division_id else None
    else:
        selected_division = None

    instrument_filter = plant_filter.copy()
    if plant_code == "123" and selected_division:
        instrument_filter["division__code"] = selected_division

    names = request.POST.getlist("gauge_name[]")

    for name in names:
        name = name.strip().upper()
        if not name:
            continue

        if GaugeMaster.objects.filter(gauge_name=name, **instrument_filter).exists():
            return JsonResponse({"duplicate": True, "name": name})

    return JsonResponse({"duplicate": False})


@login_required(login_url="signin")
def add_gauge(request):
    """View to add new gauges, with validation, file size, logging of actions."""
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

        if request.method == "POST":
            gauge_names = request.POST.getlist("gauge_name[]")
            procedure_file = request.FILES.get("procedure_file")

            if not gauge_names:
                # Log validation error
                try:
                    CreateLog(
                        request,
                        "ERROR",
                        "No gauge name provided while adding gauge",
                    )
                except Exception as e:
                    CreateLog(request, "ERROR", str(e))
                messages.error(request, "At least one gauge name is required.")
                return redirect("add_gauge")

            if procedure_file and procedure_file.size > 7 * 1024 * 1024:
                # Log validation error
                try:
                    CreateLog(
                        request,
                        "ERROR",
                        "Procedure file size exceeded 7MB during gauge creation",
                    )
                except Exception as e:
                    CreateLog(request, "ERROR", str(e))
                messages.error(request, "Procedure file must not exceed 7 MB.")
                return redirect("add_gauge")
            plant = Plant.objects.get(code=plant_code)

            division = None
            if plant_code == "123":
                if not selected_division:
                    messages.error(request, "Please select a division.")
                    return redirect("select_plant")
                division = Division.objects.get(code=selected_division)

            for name in gauge_names:
                name = name.strip().upper()

                if not name:
                    continue

                if GaugeMaster.objects.filter(
                    gauge_name=name, **instrument_filter
                ).exists():
                    # Log duplicate error
                    try:
                        CreateLog(
                            request,
                            "ERROR",
                            f"Duplicate gauge: {name}",
                        )
                    except Exception as e:
                        CreateLog(request, "ERROR", str(e))
                    messages.error(request, f"Gauge '{name}' already exists.")
                    return redirect("add_gauge")

                GaugeMaster.objects.create(
                    plant=plant,
                    division=division,
                    gauge_name=name,
                    procedure_file=procedure_file,
                    location=None,
                )

                # Log gauge creation
                try:
                    CreateLog(
                        request,
                        "INFO",
                        f"Gauge added: {name}",
                    )
                except Exception as e:
                    CreateLog(request, "ERROR", str(e))

            messages.success(request, "Gauge(s) added successfully.")
            return redirect("add_gauge")

        # ✅ LIST FOR DATATABLE
        gauges = GaugeMaster.objects.filter(**instrument_filter).order_by("gauge_name")

        return render(
            request,
            "instrumentcalib/add_guage.html",
            {
                "page_title": "Gauge Master",
                "gauges": gauges,
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to add_gauge")
    return redirect("signin")


@login_required(login_url="signin")
def edit_gauge(request, pk):
    """View to edit existing gauges"""
    if request.method == "POST":
        employee = Employee.objects.get(employee_code=request.user)
        gauge = get_object_or_404(GaugeMaster, pk=pk)
        name = request.POST.get("gauge_name", "").strip().upper()

        if not name:
            return JsonResponse({"error": "Invalid gauge name"}, status=400)

        if (
            GaugeMaster.objects.exclude(pk=pk)
            .filter(gauge_name=name, plant=employee.plant)
            .exists()
        ):
            return JsonResponse({"error": "Gauge already exists"}, status=400)

        gauge.gauge_name = name
        gauge.save()

        # Log gauge update
        try:
            CreateLog(
                request,
                "INFO",
                f"Gauge updated: {name}",
            )
        except Exception as e:
            CreateLog(request, "ERROR", str(e))

        return JsonResponse({"success": True})

    return JsonResponse({"error": "Invalid request"}, status=400)


@login_required(login_url="signin")
def delete_gauge(request, pk):
    """View to delete a gauge, with logging of the deletion action."""
    if request.method == "POST":
        gauge = get_object_or_404(GaugeMaster, pk=pk)
        deleted_name = gauge.gauge_name
        gauge.delete()

        # Log gauge deletion
        try:
            CreateLog(
                request,
                "INFO",
                f"Gauge deleted: {deleted_name}",
            )
        except Exception as e:
            CreateLog(request, "ERROR", str(e))

        return JsonResponse({"success": True})
    return JsonResponse({"error": "Invalid request"}, status=400)
