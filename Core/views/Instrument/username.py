import calendar
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from datetime import datetime, timedelta, date

from Core.utils.status import get_instrument_status
from Core.utils.createLog import CreateLog
from Core.views import plant
from ...models import (
    Instrument,
    CalibrationRecord,
    AssetLogs,
    CalibrationMasterDetail,
    InstrumentIssue,
    InstrumentRequest,
    LocationMaster,
    GaugeMaster,
    UserNameMaster,
    InstrumentMaster,
)
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Count
from django.contrib.auth.decorators import login_required
from django.db.models.functions import TruncMonth
from django.contrib.auth import logout
from django.db.models import OuterRef, Subquery, Q
from Accounts.models import Division, Employee, Plant
from dateutil.relativedelta import relativedelta
from collections import Counter
from django.utils.timezone import now

READ_ONLY_ROLES = ["1"]


@login_required(login_url="signin")
def add_username(request):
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
            usernames = request.POST.getlist("username[]")

            if not usernames:
                # Log validation error
                try:
                    CreateLog(
                        request,
                        "ERROR",
                        "No username provided while adding username",
                    )
                except Exception as e:
                    CreateLog(request, "ERROR", str(e))
                messages.error(request, "At least one username is required.")
                return redirect("add_username")
            plant = Plant.objects.get(code=plant_code)

            division = None
            if plant_code == "123":
                division = Division.objects.get(code=selected_division)
            for name in usernames:
                name = name.strip()

                if not name:
                    continue

                if UserNameMaster.objects.filter(
                    username__iexact=name, **instrument_filter
                ).exists():
                    # Log duplicate error
                    try:
                        CreateLog(
                            request,
                            "ERROR",
                            f"Duplicate username: {name}",
                        )
                    except Exception as e:
                        CreateLog(request, "ERROR", str(e))
                    messages.error(request, f"Username '{name}' already exists.")
                    return redirect("add_username")

                UserNameMaster.objects.create(
                    username=name, plant=plant, division=division
                )

                # Log username creation
                try:
                    CreateLog(
                        request,
                        "INFO",
                        f"Username added: {name}",
                    )
                except Exception as e:
                    CreateLog(request, "ERROR", str(e))

            messages.success(request, "Username(s) added successfully.")
            return redirect("add_username")

        # ✅ LIST FOR TABLE
        usernames = UserNameMaster.objects.filter(**instrument_filter).order_by(
            "username"
        )

        return render(
            request,
            "instrumentcalib/add_username.html",
            {
                "page_title": "Username Master",
                "usernames": usernames,
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to add_username")
        return redirect("signin")


@login_required(login_url="signin")
def edit_username(request, pk):
    employee = Employee.objects.get(employee_code=request.user)

    if request.method == "POST":
        user = get_object_or_404(UserNameMaster, pk=pk)
        name = request.POST.get("username", "").strip()

        if not name:
            return JsonResponse({"error": "Invalid username"}, status=400)

        if (
            UserNameMaster.objects.exclude(pk=pk)
            .filter(username__iexact=name, plant=employee.plant)
            .exists()
        ):
            return JsonResponse({"error": "Username already exists"}, status=400)

        user.username = name
        user.save()

        # Log username update
        try:
            CreateLog(
                request,
                "INFO",
                f"Username updated: {name}",
            )
        except Exception as e:
            CreateLog(request, "ERROR", str(e))

        return JsonResponse({"success": True})


@login_required(login_url="signin")
def delete_username(request, pk):
    if request.method == "POST":
        user = get_object_or_404(UserNameMaster, pk=pk)
        user.delete()

        # Log username deletion
        try:
            CreateLog(
                request,
                "INFO",
                f"Username deleted: {user.username}",
            )
        except Exception as e:
            CreateLog(request, "ERROR", str(e))

        return JsonResponse({"success": True})
