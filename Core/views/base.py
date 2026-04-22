"""Core application views for asset, service, calibration, metallurgy, and analytics."""

from datetime import date, timedelta
from django.shortcuts import render, redirect
from django.utils.timezone import now
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from Accounts.models import Employee

from ..models.extra import AssetLogs
from ..models.asset import Asset
from ..models.service_request import ServiceRequest


@login_required(login_url="signin")
def Home(request):
    """Redirect user to metallurgy dashboard or index based on role."""
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        employee = Employee.objects.get(employee_code=request.user)
        if employee.role.role_id in ["3a", "3b", "3c"]:
            return redirect("metallurgy_dashboard")

        return redirect("index")

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


@login_required(login_url="signin")
def Index(request):
    """Render dashboard with asset, calibration, and service due data."""
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        machine_ids = Asset.objects.values_list("machine_id", flat=True)
        asset_count = Asset.objects.count()

        today = date.today()
        upcoming = today + timedelta(days=5)

        service_due = ServiceRequest.objects.filter(
            schedule_date__date__range=[today, upcoming],
            status__in=["Created", "In Progress"],
        )

        overdue_services = ServiceRequest.objects.filter(
            schedule_date__lt=now(), status__in=["Created", "In Progress"]
        )

        context = {
            "machine_ids": machine_ids,
            "asset_count": asset_count,
            "overdue_services": overdue_services,
            "assets": Asset.objects.all(),
            "service_due_count": service_due.count(),
            "due_services": service_due,
        }

        return render(request, "index.html", context)

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


@login_required(login_url="signin")
def predict_machine_failure(request):
    """Render machine failure prediction based on power usage."""
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c"]:
        assets = Asset.objects.all()
        predictions = []

        for asset in assets:

            if asset.max_power == 0:
                continue

            predictions.append(
                {
                    "machine_id": asset.machine_id,
                    "max_power": asset.max_power,
                }
            )

        return render(
            request, "dashboard/failure_prediction.html", {"predictions": predictions}
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


@login_required(login_url="signin")
def about_assethub(request):
    """Render about page for AssetHub."""
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        return render(request, "about_assethub.html")

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")
