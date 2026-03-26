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

def instrument_master(request):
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
            instrument_id = request.POST.get("instrument_id")
            due_date = request.POST.get("due_date")
            certificate = request.FILES.get("certificate")
            plant = Plant.objects.get(code=plant_code)

            division = None
            if plant_code == "123":
                division = Division.objects.get(code=selected_division)
            InstrumentMaster.objects.create(
                plant=plant,
                division=division,
                instrument_id=instrument_id.upper(),
                due_date=due_date,
                certificate=certificate,
            )

            # Log instrument master creation
            try:
                CreateLog(
                    request,
                    "INFO",
                    f"Instrument master added: {instrument_id.upper()}",
                )
            except Exception as e:
                CreateLog(request, "ERROR", str(e))

            return redirect("instrument_master")

        masters = InstrumentMaster.objects.filter(**instrument_filter).order_by("-id")

        return render(request, "instrumentcalib/add_master.html", {"masters": masters})
    else:
        AssetLogs.log(request, "2", "Unauthorized access to add_username")
        return redirect("signin")


def edit_instrument_master(request, pk):

    master = get_object_or_404(InstrumentMaster, pk=pk)

    if request.method == "POST":
        instrument_id = request.POST.get("instrument_id")

        master.instrument_id = instrument_id.upper()
        master.save()

        # Log instrument master update
        try:
            CreateLog(
                request,
                "INFO",
                f"Instrument master updated: {instrument_id.upper()}",
            )
        except Exception as e:
            CreateLog(request, "ERROR", str(e))

        return JsonResponse({"status": "success"})

    return JsonResponse({"error": "Invalid request"}, status=400)


def delete_instrument_master(request, pk):

    master = get_object_or_404(InstrumentMaster, pk=pk)
    master_id = master.instrument_id
    master.delete()

    # Log instrument master deletion
    try:
        CreateLog(request, "INFO", f"Instrument master deleted: {master_id}")
    except Exception as e:
        CreateLog(request, "ERROR", str(e))

    return JsonResponse({"status": "deleted"})

