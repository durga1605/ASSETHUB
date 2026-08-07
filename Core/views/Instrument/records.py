"""Views for displaying instrument record instruments,"""

from datetime import timedelta

from dateutil.relativedelta import relativedelta
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.db.models import OuterRef, Subquery
from django.shortcuts import redirect, render
from django.utils import timezone

from Accounts.models import Employee

from ...models.extra import AssetLogs
from ...models.instruments import CalibrationRecord, GaugeMaster, Instrument

READ_ONLY_ROLES = ["1"]


@login_required(login_url="signin")
def instrument_list(request):
    """View to display a list of instruments with their calibration status and logging."""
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

        instruments = []

        today = timezone.now().date()
        due_soon_limit = today + timedelta(days=10)

        for inst in Instrument.objects.filter(**instrument_filter).prefetch_related(
            "calibration_sop", "part_gauges"
        ):
            # ✅ TRUE latest calibration record
            last_record = (
                CalibrationRecord.objects.filter(instrument=inst, **instrument_filter)
                .order_by("-date", "-id")  # 🔥 IMPORTANT FIX
                .first()
            )

            # ❌ HIDE if latest status is FAIL or STO
            if last_record and last_record.status in [
                "FAIL",
                "STO",
            ]:
                continue

            last_calibration_date = inst.calibration_date

            # Planned & Next calibration
            if inst.calibration_unit == "days":
                planned_calibration_date = last_calibration_date + timedelta(
                    days=inst.calibration_frequency
                )
                next_calibration_date = planned_calibration_date + timedelta(
                    days=inst.calibration_frequency
                )

            elif inst.calibration_unit == "months":
                planned_calibration_date = last_calibration_date + relativedelta(
                    months=inst.calibration_frequency
                )
                next_calibration_date = planned_calibration_date + relativedelta(
                    months=inst.calibration_frequency
                )

            elif inst.calibration_unit == "years":
                planned_calibration_date = last_calibration_date + relativedelta(
                    years=inst.calibration_frequency
                )
                next_calibration_date = planned_calibration_date + relativedelta(
                    years=inst.calibration_frequency
                )
            else:
                planned_calibration_date = None
                next_calibration_date = None

            actual_calibration_date = last_record.date if last_record else None

            if not planned_calibration_date:
                status = "NO PLAN"
            elif planned_calibration_date < today:
                status = "OVERDUE"
            elif today <= planned_calibration_date <= due_soon_limit:
                status = "DUE SOON"
            else:
                status = "SCHEDULED"

            if status in ["OVERDUE", "DUE SOON"]:
                actual_calibration_date = None

            inst.last_calibration_date = last_calibration_date
            inst.planned_calibration_date = planned_calibration_date
            inst.actual_calibration_date = actual_calibration_date
            inst.next_calibration_date_view = next_calibration_date
            inst.status = status
            gauge = GaugeMaster.objects.filter(
                gauge_name__iexact=inst.name, **instrument_filter
            ).first()
            inst.procedure_file = gauge.procedure_file if gauge else None

            instruments.append(
                {
                    "id": inst.id,
                    "instrument_id": inst.instrument_id,
                    "name": inst.name,
                    "instrument_description": inst.instrument_description,
                    "last_calibration_date": (
                        last_calibration_date.isoformat()
                        if last_calibration_date
                        else None
                    ),
                    "planned_calibration_date": (
                        planned_calibration_date.isoformat()
                        if planned_calibration_date
                        else None
                    ),
                    "calibration_frequency": inst.calibration_frequency,
                    "calibration_unit": inst.calibration_unit,
                    "status": status,
                    "location": inst.issued_location,
                    "manufacturer": (
                        str(inst.manufacturer) if inst.manufacturer else None
                    ),
                    "calibration_supplier": (
                        inst.calibration_supplier.calibration_supplier_name
                        if inst.calibration_supplier
                        else None
                    ),
                    "service_provider": (
                        inst.service_provider.service_provider_name
                        if inst.service_provider
                        else None
                    ),
                    "procedure_file": (
                        gauge.procedure_file.url
                        if gauge and gauge.procedure_file
                        else None
                    ),
                    "calibration_sop_files": [
                        {
                            "url": sop.file.url,
                            "name": sop.file.name.rsplit("/", 1)[-1],
                        }
                        for sop in inst.calibration_sop.all()
                        if sop.file
                    ],
                    "part_gauges": [
                        {
                            "url": pg.file.url,
                            "name": pg.file.name.rsplit("/", 1)[-1],
                        }
                        for pg in inst.part_gauges.all()
                        if pg.file
                    ],
                    "can_delete": user_role in ["2", "4b"],
                }
            )
        user_role = str(employee.role.role_id).strip().lower()
        can_write = user_role != "1"
        return render(
            request,
            "instrumentcalib/instrument_list.html",
            {
                "instruments": instruments,
                "page_title": "Instrument Calibration",
                "can_write": can_write,
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to instrument_list")
    logout(request)
    return redirect("signin")


@login_required(login_url="signin")
def calibrated_parts(request):
    """View to display all PASS calibration records"""

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        # ---------------------------------------------------
        # Plant Filter
        # ---------------------------------------------------
        if user_role in ["2", "4b"]:
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
            plant_code = selected_plant

        else:
            plant_filter = {"plant": employee.plant}
            plant_code = employee.plant.code

        # ---------------------------------------------------
        # Division Filter
        # ---------------------------------------------------
        if plant_code == "123":
            if user_role == "2":
                selected_division = request.session.get("selected_division")
            else:
                selected_division = employee.division.code

        else:
            selected_division = None

        calibration_filter = plant_filter.copy()

        if plant_code == "123" and selected_division:
            calibration_filter["division__code"] = selected_division

        # ---------------------------------------------------
        # All PASS Records (Approved + Pending)
        # ---------------------------------------------------
        records = (
            CalibrationRecord.objects.filter(status="PASS", **calibration_filter)
            .select_related("instrument")
            .order_by("-date", "-id")
        )

        return render(
            request,
            "instrumentcalib/completed_instruments.html",
            {"records": records},
        )

    AssetLogs.log(request, "2", "Unauthorized access to calibrated_parts")
    logout(request)

    return redirect("signin")


@login_required(login_url="signin")
def sto_list(request):
    """View to display a list of instruments with STO status"""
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

        sto_records = CalibrationRecord.objects.filter(
            status="STO", **instrument_filter
        ).order_by("-date")
        return render(
            request,
            "instrumentcalib/sto_list.html",
            {
                "sto_records": sto_records,
                "page_title": "STO Instruments",
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


@login_required(login_url="signin")
def service_instrument_list(request):
    """View to display a list of instruments currently under service and logging."""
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

        service_records = CalibrationRecord.objects.filter(
            status="SERVICE", **instrument_filter
        ).order_by("-date")
        return render(
            request,
            "instrumentcalib/service_list.html",
            {
                "service_records": service_records,
                "page_title": "STO Instruments",
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


@login_required(login_url="signin")
def rejection_list(request):
    """View to display a list of instruments with FAIL status and logging."""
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

        # 🔥 Subquery to get latest calibration record per instrument
        latest_record = (
            CalibrationRecord.objects.filter(
                **instrument_filter, instrument=OuterRef("instrument")
            )
            .order_by("-date", "-id")
            .values("id")[:1]
        )

        # ✅ Only instruments whose LATEST record is FAIL
        rejected = (
            CalibrationRecord.objects.filter(
                **instrument_filter, id__in=Subquery(latest_record), status="FAIL"
            )
            .select_related("instrument")
            .order_by("-date")
        )

        return render(
            request,
            "instrumentcalib/rejection_list.html",
            {
                "rejected": rejected,
                "page_title": "Rejected Instruments",
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to rejection_list")
    logout(request)
    return redirect("signin")


@login_required(login_url="signin")
def service(request):
    """View to display a list of instruments currently under service and logging."""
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
        # 🔥 Latest calibration record per instrument
        latest_record = CalibrationRecord.objects.filter(
            **instrument_filter, instrument=OuterRef("instrument")
        ).order_by("-date", "-id")

        service_records = (
            CalibrationRecord.objects.filter(status="SERVICE", **instrument_filter)
            .annotate(latest_status=Subquery(latest_record.values("status")[:1]))
            .filter(latest_status="SERVICE")
            .select_related("instrument")
            .order_by("-date")
        )

        # Enrich instrument data (same as before)
        for record in service_records:
            inst = record.instrument
            last_calibration_date = inst.calibration_date

            if inst.calibration_unit == "days":
                planned_calibration_date = last_calibration_date + timedelta(
                    days=inst.calibration_frequency
                )
                next_calibration_date = planned_calibration_date + timedelta(
                    days=inst.calibration_frequency
                )

            elif inst.calibration_unit == "months":
                planned_calibration_date = last_calibration_date + relativedelta(
                    months=inst.calibration_frequency
                )
                next_calibration_date = planned_calibration_date + relativedelta(
                    months=inst.calibration_frequency
                )

            elif inst.calibration_unit == "years":
                planned_calibration_date = last_calibration_date + relativedelta(
                    years=inst.calibration_frequency
                )
                next_calibration_date = planned_calibration_date + relativedelta(
                    years=inst.calibration_frequency
                )
            else:
                planned_calibration_date = None
                next_calibration_date = None

            record.last_calibration_date = last_calibration_date
            record.planned_calibration_date = planned_calibration_date
            record.actual_calibration_date = None
            record.next_calibration_date_view = next_calibration_date

        return render(
            request,
            "instrumentcalib/service_list.html",
            {
                "service_records": service_records,
                "page_title": "Instruments Under Service",
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to service_instrument_list")
    logout(request)
    return redirect("signin")
