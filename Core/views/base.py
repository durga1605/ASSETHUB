"""Core application views for asset, service, calibration, metallurgy, and analytics."""

from datetime import date, timedelta

from django.db import models
from django.db.models import Q
from django.shortcuts import render, redirect
from django.utils.timezone import now
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from Accounts.models import Employee

from ..models import Asset, CalibrationTool, ServiceRequest, WeeklyPowerUsage, AssetLogs


@login_required(login_url="signin")
def Home(request):
    """Redirect user to metallurgy dashboard or index based on role."""
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        employee = Employee.objects.get(employee_code=request.user)
        if employee.role.role_id in ["3a", "3b", "3c"]:
            return redirect("metallurgy_dashboard")
        else:
            return redirect("index")
    else:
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

        due_tools = CalibrationTool.objects.filter(
            next_calibration_date__range=[today, upcoming]
        )

        overdue_tools = CalibrationTool.objects.filter(
            next_calibration_date__lt=today
        ).filter(
            Q(actual_calibration_date__isnull=True)
            | Q(actual_calibration_date__lt=models.F("next_calibration_date"))
        )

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
            "due_count": due_tools.count(),
            "overdue_count": overdue_tools.count() + overdue_services.count(),
            "due_tools": due_tools,
            "overdue_tools": overdue_tools,
            "overdue_services": overdue_services,
            "assets": Asset.objects.all(),
            "service_due_count": service_due.count(),
            "due_services": service_due,
        }

        return render(request, "index.html", context)
    else:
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
            weekly_usages = WeeklyPowerUsage.objects.filter(asset=asset).order_by(
                "-week_start"
            )[:4]
            if not weekly_usages:
                continue

            avg_power = sum([usage.average_power for usage in weekly_usages]) / len(
                weekly_usages
            )

            if asset.max_power == 0:
                continue

            power_ratio = avg_power / asset.max_power

            # Simple heuristic: if using 90%+ of max power, flag as high risk
            if power_ratio >= 0.9:
                remaining_weeks = int(
                    (1.0 - power_ratio) * 10
                )  # simple linear degradation model
                failure_date = date.today() + timedelta(weeks=remaining_weeks)
                predictions.append(
                    {
                        "machine_id": asset.machine_id,
                        "avg_power": round(avg_power, 2),
                        "max_power": asset.max_power,
                        "failure_date": failure_date,
                        "days_left": (failure_date - date.today()).days,
                    }
                )

        return render(
            request, "dashboard/failure_prediction.html", {"predictions": predictions}
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


@login_required(login_url="signin")
def about_assethub(request):
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        return render(request, "about_assethub.html")
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")
