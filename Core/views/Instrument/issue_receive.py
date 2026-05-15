"""Django views for instrument calibration management"""

from django.shortcuts import render, redirect
from django.utils.timezone import now
from django.utils import timezone
from django.contrib import messages
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from Accounts.models import Division, Employee, Plant
from Core.utils.createLog import CreateLog
from ...models.extra import AssetLogs
from ...models.instruments import (
    Instrument,
    InstrumentIssue,
    InstrumentRequest,
    LocationMaster,
    Vendordetails,
)

READ_ONLY_ROLES = ["1"]


@login_required(login_url="signin")
def instrument_request(request):
    """View to handle instrument requests from users."""

    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:

        # ---------- Plant Logic ----------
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

        # ---------- Instruments ----------
        instruments = (
            Instrument.objects.filter(**instrument_filter)
            .order_by("name")
            .distinct("name")
        )

        locations = LocationMaster.objects.filter(**instrument_filter)

        vendors = Vendordetails.objects.filter(**plant_filter).order_by("vendor_code")

        plant = Plant.objects.get(code=plant_code)

        division = None

        if plant_code == "123":
            division = Division.objects.get(code=selected_division)

        # ---------- POST ----------
        if request.method == "POST":

            instrument_id = request.POST.get("instrument")

            request_type = request.POST.get("request_type", "INHOUSE")

            location = request.POST.get("location", "").strip()

            vendor_id = request.POST.get("vendor")

            vendor_person_name = (
                request.POST.get("vendor_person_name", "").strip().upper()
            )

            machine = request.POST.get("machine_name", "").strip()

            # ---------- Validation ----------
            if not instrument_id:

                try:
                    CreateLog(
                        request,
                        "ERROR",
                        "No instrument selected during request",
                    )

                except Exception as e:
                    CreateLog(request, "ERROR", str(e))

                messages.error(request, "Please select an instrument")

                return redirect("instrument_request")

            try:
                instrument = Instrument.objects.get(id=instrument_id)

            except Instrument.DoesNotExist:

                try:
                    CreateLog(
                        request,
                        "ERROR",
                        f"Invalid instrument selected: {instrument_id}",
                    )

                except Exception as e:
                    CreateLog(request, "ERROR", str(e))

                messages.error(request, "Invalid instrument selected")

                return redirect("instrument_request")

            # ---------- Vendor Logic ----------
            selected_vendor = None

            if request_type == "VENDOR":

                if not vendor_id:

                    messages.error(request, "Please select a vendor")

                    return redirect("instrument_request")

                try:
                    selected_vendor = Vendordetails.objects.get(id=vendor_id)

                except Vendordetails.DoesNotExist:

                    messages.error(request, "Invalid vendor selected")

                    return redirect("instrument_request")

                if not vendor_person_name:

                    messages.error(
                        request,
                        "Please enter vendor person name",
                    )

                    return redirect("instrument_request")

            # ---------- Inhouse Validation ----------
            if request_type == "INHOUSE":

                if not location:

                    messages.error(request, "Please enter location")

                    return redirect("instrument_request")

            # ---------- Create Request ----------
            InstrumentRequest.objects.create(
                plant=plant,
                division=division,
                instrument=instrument,
                requested_by=(
                    f"{request.user.username}" f" - " f"{request.user.first_name}"
                ),
                location=location.upper(),
                machine_name=machine.upper(),
                request_type=request_type,
                vendor=selected_vendor,
                vendor_person_name=vendor_person_name,
            )

            # ---------- Logs ----------
            try:

                log_message = (
                    f"Instrument requested: "
                    f"{instrument.instrument_id} "
                    f"- By: {request.user.username}"
                )

                if request_type == "VENDOR" and selected_vendor:

                    log_message += f" | Vendor: " f"{selected_vendor.vendor_code}"

                CreateLog(
                    request,
                    "INFO",
                    log_message,
                )

            except Exception as e:

                CreateLog(request, "ERROR", str(e))

            messages.success(
                request,
                "Instrument requested successfully!",
            )

            return redirect("instrument_request")

        # ---------- GET ----------
        requests = (
            InstrumentRequest.objects.filter(**instrument_filter)
            .select_related(
                "instrument",
                "vendor",
            )
            .order_by("-created_at")
        )

        return render(
            request,
            "instrumentcalib/request_instrument.html",
            {
                "instruments": instruments,
                "locations": locations,
                "vendors": vendors,
                "requests": requests,
                "now": now(),
            },
        )

    AssetLogs.log(
        request,
        "2",
        "Unauthorized access to add_username",
    )

    return redirect("signin")


@login_required(login_url="signin")
def issue_instrument(request):
    """View to handle the issuance of instruments based on requests."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:

        # ---------- Plant Logic ----------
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
        # 🔹 Only show REQUESTED items
        requests = (
            InstrumentRequest.objects.filter(**instrument_filter)
            .select_related("instrument")
            .order_by("-created_at")
        )
        vendors = Vendordetails.objects.filter(**plant_filter).order_by("vendor_code")

        return render(
            request,
            "instrumentcalib/issue_page.html",
            {
                "requests": requests,
                "vendors": vendors,
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to add_username")
    return redirect("signin")


@login_required(login_url="signin")
def process_issue(request):
    """View to process the issuance of an instrument based on a request."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:

        # ---------- Plant Logic ----------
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
        if request.method == "POST":
            request_id = request.POST.get("request_id")
            instrument_id = request.POST.get("instrument_id")

            req = InstrumentRequest.objects.filter(**instrument_filter).get(
                id=request_id
            )
            instrument = Instrument.objects.filter(**instrument_filter).get(
                id=instrument_id
            )
            plant = Plant.objects.get(code=plant_code)

            division = None
            if plant_code == "123":
                division = Division.objects.get(code=selected_division)
            last_record = instrument.calibrationrecord_set.order_by("-date").first()
            InstrumentIssue.objects.create(
                plant=plant,
                division=division,
                request=req,
                instrument=instrument,
                issued_by=str(request.user.first_name),
                instrument_description=instrument.instrument_description,
                calibration_due_date=instrument.next_calibration_date(),
                last_calibration_date=last_record.date if last_record else None,
                certificate=last_record.certificate if last_record else None,
                part_no=instrument.part_number,
            )
            instrument.is_issued = True
            instrument.current_location = req.location

            # Log instrument save before .save()
            try:
                CreateLog(
                    request,
                    "INFO",
                    f"Instrument updated (issued): {instrument.instrument_id}",
                )
            except Exception as e:
                CreateLog(request, "ERROR", str(e))

            instrument.save()
            req.status = "ISSUED"
            req.save()

            # Log instrument issue
            try:
                CreateLog(
                    request,
                    "INFO",
                    f"Instrument issued: {instrument.instrument_id} - Issued by: {request.user}",
                )
            except Exception as e:
                CreateLog(request, "ERROR", str(e))

            messages.success(request, "Instrument issued successfully!")
            return redirect("issue_instrument")
        return redirect("issue_instrument")

    AssetLogs.log(request, "2", "Unauthorized access to add_username")
    return redirect("signin")


def get_instruments(request):
    """AJAX view to fetch instruments based on name filter for issue process."""
    name = request.GET.get("name")

    instruments = Instrument.objects.filter(name=name, is_issued=False)

    data = []
    for i in instruments:
        last_record = i.calibrationrecord_set.order_by("-date").first()

        data.append(
            {
                "id": i.id,
                "instrument_id": i.instrument_id,
                "desc": i.instrument_description,
                # ✅ Correct fields
                "due": (
                    i.next_calibration_date().strftime("%Y-%m-%d")
                    if i.next_calibration_date()
                    else ""
                ),
                "last": last_record.date.strftime("%Y-%m-%d") if last_record else "",
                "cert": (
                    last_record.certificate.url
                    if last_record and last_record.certificate
                    else ""
                ),
                "part": i.part_number,
            }
        )

    return JsonResponse(data, safe=False)


@login_required(login_url="signin")
def issue_detail(request, request_id):
    """View to display details of a specific instrument request before issuance."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:

        # ---------- Plant Logic ----------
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

        req = InstrumentRequest.objects.select_related("instrument").get(id=request_id)

        issued_instruments = InstrumentIssue.objects.filter(
            return_date__isnull=True
        ).values_list("instrument_id", flat=True)

        instruments = Instrument.objects.filter(
            **instrument_filter, name=req.instrument.name
        ).exclude(id__in=issued_instruments)

        return render(
            request,
            "instrumentcalib/issues_detail.html",
            {
                "req": req,
                "instruments": instruments,
                "now": timezone.now(),
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to add_username")
    return redirect("signin")


@login_required(login_url="signin")
def receive_instrument(request, request_id):
    """View to handle the receiving of an instrument based on a request."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:

        # ---------- Plant Logic ----------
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

        # ✅ CORRECT: Get issue by request_id
        issue = InstrumentIssue.objects.filter(
            request_id=request_id, **instrument_filter
        ).first()

        if not issue:
            # Log error
            try:
                CreateLog(
                    request,
                    "ERROR",
                    f"No issue record found for request_id: {request_id}",
                )
            except Exception as e:
                CreateLog(request, "ERROR", str(e))
            messages.error(request, "No issue record found!")
            return redirect("issue_instrument")

        # ❌ If not returned yet → cannot receive
        if not issue.return_date:
            messages.warning(request, "Instrument not yet returned by user!")
            return redirect("issue_instrument")

        # ❌ Prevent duplicate receive
        if issue.received_date:
            messages.warning(request, "Already received!")
            return redirect("issue_instrument")

        instrument = issue.instrument

        # ✅ SAVE RECEIVE DETAILS
        issue.received_date = timezone.now()
        issue.received_by = request.user  # 🔥 important
        issue.status = "RECEIVED"
        issue.save()

        # ✅ Update instrument status
        instrument.is_issued = False
        instrument.current_location = "STORE"

        # Log instrument receive
        try:
            CreateLog(
                request,
                "INFO",
                f"Instrument received: {instrument.instrument_id}",
            )
        except Exception:
            CreateLog(
                request,
                "ERROR",
                f"Error creating log for receiving instrument: {instrument.instrument_id}",
            )

        instrument.save()

        # ✅ Update request status
        issue.request.status = "COMPLETED"
        issue.request.save()

        messages.success(request, "Instrument received successfully!")

        return redirect("issue_instrument")

    AssetLogs.log(request, "2", "Unauthorized access to add_username")
    return redirect("signin")


@login_required(login_url="signin")
def return_instrument(request, request_id):
    """View to handle the return of an instrument based on a request."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    # ---------- Plant Logic (same as issue view) ----------
    if user_role in ["2", "4b"]:
        if not selected_plant:
            return redirect("select_plant")
        plant_code = selected_plant
    else:
        plant_code = employee.plant.code

    try:
        req = InstrumentRequest.objects.get(id=request_id)
    except InstrumentRequest.DoesNotExist:
        # Log error
        try:
            CreateLog(
                request,
                "ERROR",
                f"Request not found: {request_id}",
            )
        except Exception as e:
            CreateLog(request, "ERROR", str(e))
        messages.error(request, "Request not found")
        return redirect("instrument_request")

    # ✅ Plant validation
    if req.plant.code != plant_code:
        # Log error
        try:
            CreateLog(
                request,
                "ERROR",
                f"Unauthorized plant access  {req.plant.code}",
            )
        except Exception as e:
            CreateLog(request, "ERROR", str(e))
        messages.error(request, "Unauthorized plant access")
        return redirect("instrument_request")

    # ❌ No division check here

    # ✅ Status validation
    if req.status != "ISSUED":
        # Log error
        try:
            CreateLog(
                request,
                "ERROR",
                f"Invalid return action: Request ID {request_id}, Current status: {req.status}",
            )
        except Exception as e:
            CreateLog(request, "ERROR", str(e))
        messages.error(request, "Invalid return action")
        return redirect("instrument_request")

    # ✅ Update return details
    req.status = "RETURNED"
    req.returned_by = employee
    req.returned_at = timezone.now()
    req.save()
    issue = InstrumentIssue.objects.filter(request_id=request_id).first()

    if issue:
        issue.return_date = timezone.now()
        issue.returned_by = request.user.first_name
        issue.status = "RETURNED"
        issue.save()
    messages.success(
        request, "Instrument returned successfully. Waiting for store receive."
    )
    return redirect("instrument_request")
