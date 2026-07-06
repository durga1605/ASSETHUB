"""Views for managing service provider details."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from Accounts.models import Division, Employee, Plant
from Core.utils.createLog import CreateLog

from ...models.extra import AssetLogs
from ...models.instruments import ServiceProviderDetails

READ_ONLY_ROLES = ["1"]


@login_required(login_url="signin")
def add_service_provider(request):
    """View to add service provider master."""

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    allowed_roles = [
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
    ]

    if user_role not in allowed_roles:
        AssetLogs.log(
            request,
            "2",
            "Unauthorized access to Service Provider Master",
        )
        return redirect("signin")

    # ------------------------------------
    # Plant Filter
    # ------------------------------------

    if user_role in ["2", "4b"]:

        if not selected_plant:
            return redirect("select_plant")

        plant_filter = {"plant__code": selected_plant}
        plant_code = selected_plant

    else:

        plant_filter = {"plant": employee.plant}
        plant_code = employee.plant.code

    # ------------------------------------
    # Division Filter
    # ------------------------------------

    if plant_code == "123":

        if user_role == "2":
            selected_division = request.session.get("selected_division")
        else:
            selected_division = employee.division.code

    else:

        selected_division = None

    service_provider_filter = plant_filter.copy()

    if plant_code == "123" and selected_division:
        service_provider_filter["division__code"] = selected_division

    # ------------------------------------
    # SAVE
    # ------------------------------------

    if request.method == "POST":
        service_provider_ids = request.POST.getlist("service_provider_id[]")
        service_provider_names = request.POST.getlist("service_provider_name[]")

        service_provider_remarks = request.POST.getlist("service_provider_remarks[]")

        if not service_provider_names:

            messages.error(
                request,
                "Please enter at least one Service Provider.",
            )

            return redirect("add_service_provider")

        plant = Plant.objects.get(code=plant_code)

        division = None

        if plant_code == "123":
            division = Division.objects.get(code=selected_division)

        for index, name in enumerate(service_provider_names):
            provider_id = service_provider_ids[index].strip().upper()

            name = service_provider_names[index].strip().upper()

            remarks = ""

            if index < len(service_provider_remarks):
                remarks = service_provider_remarks[index].strip().upper()

            if not provider_id or not name:
                continue

            duplicate = ServiceProviderDetails.objects.filter(
                service_provider_id=provider_id,
                **service_provider_filter,
            ).exists()

            if duplicate:
                messages.error(
                    request,
                    f"Service Provider ID '{provider_id}' already exists.",
                )

                try:

                    CreateLog(
                        request,
                        "ERROR",
                        f"Duplicate Service Provider id : {provider_id}",
                    )

                except Exception as ex:

                    CreateLog(request, "ERROR", str(ex))

                return redirect("add_service_provider")

            ServiceProviderDetails.objects.create(
                plant=plant,
                division=division,
                service_provider_id=provider_id,
                service_provider_name=name,
                service_provider_remarks=remarks,
            )

            try:

                CreateLog(
                    request,
                    "INFO",
                    f"Service Provider Created : {name}",
                )

            except Exception as ex:

                CreateLog(request, "ERROR", str(ex))

        messages.success(
            request,
            "Service Provider(s) added successfully.",
        )

        return redirect("add_service_provider")

    service_providers = ServiceProviderDetails.objects.filter(
        **service_provider_filter
    ).order_by("service_provider_name")

    return render(
        request,
        "instrumentcalib/service_provider.html",
        {
            "page_title": "Service Provider Master",
            "service_providers": service_providers,
        },
    )


@login_required(login_url="signin")
def edit_service_provider(request, service_provider_id):
    """View to edit an existing service provider."""

    if request.method != "POST":
        return JsonResponse(
            {"error": "Invalid request"},
            status=400,
        )

    employee = Employee.objects.get(employee_code=request.user)
    service_provider_code = request.POST.get("service_provider_id", "").strip().upper()
    service_provider = get_object_or_404(
        ServiceProviderDetails,
        id=service_provider_id,
    )

    service_provider_name = (
        request.POST.get(
            "service_provider_name",
            "",
        )
        .strip()
        .upper()
    )

    service_provider_remarks = (
        request.POST.get(
            "service_provider_remarks",
            "",
        )
        .strip()
        .upper()
    )
    if not service_provider_code:
        return JsonResponse(
            {"error": "Service Provider ID is required."},
            status=400,
        )
    if not service_provider_name:

        return JsonResponse(
            {"error": "Service Provider name is required."},
            status=400,
        )

    duplicate = (
        ServiceProviderDetails.objects.exclude(id=service_provider_id)
        .filter(
            service_provider_id=service_provider_code,
            plant=employee.plant,
        )
        .exists()
    )

    if duplicate:
        return JsonResponse(
            {"error": "Service Provider ID already exists."},
            status=400,
        )
    service_provider.service_provider_id = service_provider_code
    service_provider.service_provider_name = service_provider_name
    service_provider.service_provider_remarks = service_provider_remarks

    service_provider.save()

    try:

        CreateLog(
            request,
            "INFO",
            f"Service Provider Updated : {service_provider_name}",
        )

    except Exception as ex:

        CreateLog(request, "ERROR", str(ex))

    return JsonResponse(
        {
            "success": True,
        }
    )


@login_required(login_url="signin")
def delete_service_provider(request, service_provider_id):
    """View to delete a service provider."""

    if request.method != "POST":

        return JsonResponse(
            {
                "error": "Invalid request",
            },
            status=400,
        )

    service_provider = get_object_or_404(
        ServiceProviderDetails,
        id=service_provider_id,
    )

    service_provider_name = service_provider.service_provider_name

    service_provider.delete()

    try:

        CreateLog(
            request,
            "INFO",
            f"Service Provider Deleted : {service_provider_name}",
        )

    except Exception as ex:

        CreateLog(request, "ERROR", str(ex))

    return JsonResponse(
        {
            "success": True,
        }
    )
