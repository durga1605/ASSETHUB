"""Core application views for asset, service, calibration, and analytics."""

import json
from datetime import datetime, date, timedelta
import traceback  # Standard library first

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.files.storage import FileSystemStorage
from django.db import models
from django.db.models.functions import TruncMonth
from django.db.models import Q, Sum, IntegerField, Max, Count, OuterRef
from django.db.models.functions import Cast, Substr
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.timezone import now
from django.utils import timezone
from django.utils.dateparse import parse_datetime, parse_date
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.cache import never_cache

from collections import defaultdict
from dateutil.relativedelta import relativedelta  # Third-party packages after Django


from .models import (
    Asset,
    ServiceRequest,
    ServiceTask,
    ServiceTaskImage,
    PowerConsumption,
    CalibrationTool,
    ToolCalibration,
    WeeklyPowerUsage,
    ChecklistSubmission,
    ChecklistItem,
    ChecklistTemplate,
)


def Index(request):
    """Render the dashboard with asset, calibration, and service due data."""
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


def asset_list(request):
    """Display and add assets."""
    if request.method == "POST":
        machine_id = request.POST.get("machine_id")
        machine_type = request.POST.get("machine_type")
        install_date = request.POST.get("install_date")
        maint_date = request.POST.get("maint_date")
        maintenance_date = request.POST.get("maintenance_date")
        min_power = request.POST.get("min_power")
        max_power = request.POST.get("max_power")
        print("machine_id", machine_id)

        if not min_power or not max_power:
            return render(
                request,
                "machine_asset/addasset.html",
                {
                    "assets": Asset.objects.all(),
                    "error": "Min and Max power are required.",
                },
            )

        Asset.objects.create(
            machine_id=machine_id,
            machine_type=machine_type,
            install_date=install_date,
            maint_date=maint_date,
            maintenance_date=maintenance_date,
            min_power=min_power,
            max_power=max_power,
        )
        return redirect("asset_list")

    assets = Asset.objects.all()
    return render(request, "machine_asset/addasset.html", {"assets": assets})


def view_asset(request, asset_id):
    """View details of a specific asset."""
    asset = get_object_or_404(Asset, pk=asset_id)
    return render(request, "machine_asset/viewasset.html", {"asset": asset})


def edit_asset(request, asset_id):
    """Edit an existing asset."""
    asset = get_object_or_404(Asset, pk=asset_id)

    if request.method == "POST":
        asset.machine_id = request.POST["machine_id"]
        asset.machine_type = request.POST["machine_type"]
        asset.install_date = request.POST["install_date"]
        asset.maint_date = request.POST["maint_date"]
        asset.maintenance_date = request.POST.get("maintenance_date")
        asset.min_power = request.POST["min_power"]
        asset.max_power = request.POST["max_power"]
        asset.save()
        return redirect("asset_list")

    return render(request, "machine_asset/editasset.html", {"asset": asset})


def delete_asset(request, asset_id):
    """Delete an asset."""
    asset = get_object_or_404(Asset, pk=asset_id)
    asset.delete()
    return redirect("asset_list")


def service_request_list(request):
    """List all service requests."""
    services = ServiceRequest.objects.all().order_by("-requested_date")
    selected_id = request.GET.get("selected")
    selected_service = None

    if selected_id:
        selected_service = ServiceRequest.objects.filter(id=selected_id).first()

    return render(
        request,
        "servicerequest/service.html",
        {"services": services, "selected_service": selected_service},
    )


def service_status_chart(request):
    current_year = now().year  # or hardcode to 2025 if needed

    # ✅ Filter by current year
    service_data = (
        ServiceRequest.objects.filter(requested_date__year=current_year)
        .annotate(month=TruncMonth("requested_date"))
        .values("month", "status")
        .annotate(count=Count("id"))
        .order_by("month")
    )

    # Prepare chart data
    months = [datetime(current_year, m, 1).strftime("%b") for m in range(1, 13)]
    status_data = {
        "Created": [0] * 12,
        "In Progress": [0] * 12,
        "Completed": [0] * 12,
    }

    for entry in service_data:
        month_index = entry["month"].month - 1
        status = entry["status"]
        count = entry["count"]
        if status in status_data:
            status_data[status][month_index] = count

    return render(
        request,
        "servicerequest/service_chart.html",
        {
            "months": months,
            "created_data": status_data["Created"],
            "inprogress_data": status_data["In Progress"],
            "completed_data": status_data["Completed"],
        },
    )


def view_service(request, service_id):
    """View details of a specific service request."""
    service = get_object_or_404(ServiceRequest, id=service_id)

    service.mark_in_progress()

    return render(request, "servicerequest/viewservice.html", {"service": service})


def edit_service(request, service_id):
    """Edit a service request."""
    service = get_object_or_404(ServiceRequest, id=service_id)

    if service.status == "Completed":
        messages.warning(
            request, "This service request is completed and cannot be edited."
        )
        return redirect("service_request_list")

    if request.method == "POST":
        print("POST received for service update")
        print("Editing Service ID:", service.id)

        # Get form data
        machine_name = request.POST.get("machine_name")
        machine_id = request.POST.get("machine_id")
        error_date_str = request.POST.get("error_date")
        requested_date_str = request.POST.get("requested_date")
        schedule_date_str = request.POST.get("schedule_date")
        machine_status = request.POST.get("machine_status")
        priority = request.POST.get("priority")
        comments = request.POST.get("comments")
        new_image = request.FILES.get("image")

        print("Raw Dates:", error_date_str, requested_date_str, schedule_date_str)

        # Convert dates safely
        try:
            error_date = (
                datetime.strptime(error_date_str.strip(), "%Y-%m-%d %H:%M")
                if error_date_str
                else None
            )
            requested_date = (
                datetime.strptime(requested_date_str.strip(), "%Y-%m-%d").date()
                if requested_date_str
                else None
            )
            schedule_date = (
                datetime.strptime(schedule_date_str.strip(), "%Y-%m-%d %H:%M")
                if schedule_date_str
                else None
            )
        except ValueError as e:
            print("Date parsing error:", e)
            messages.error(request, "Invalid date/time format.")
            return redirect(f"{reverse('service_request_list')}?selected={service.id}")

        # Handle new image upload
        if new_image:
            fs = FileSystemStorage()
            image_file = fs.save(new_image.name, new_image)
            service.image = image_file

        # Update fields
        service.machine_name = machine_name
        service.machine_id = machine_id
        service.error_date = error_date
        service.requested_date = requested_date
        service.schedule_date = schedule_date
        service.machine_status = machine_status
        service.priority = priority
        service.comments = comments

        print(
            "Before save:",
            service.machine_name,
            service.priority,
            service.machine_status,
        )
        service.save()
        print("After save:", ServiceRequest.objects.get(id=service.id).machine_name)

        messages.success(request, "Service request updated successfully.")
        return redirect(f"{reverse('service_request_list')}?selected={service.id}")

    return render(request, "servicerequest/editservice.html", {"service": service})


def delete_service(request, service_id):
    """Delete a service request."""
    try:
        service = ServiceRequest.objects.get(id=service_id)
        service.delete()
        messages.success(request, "Service request deleted successfully.")
    except ServiceRequest.DoesNotExist:
        messages.error(
            request, "Service request does not exist or has already been deleted."
        )
    return redirect("service_request_list")


def update_service(request, service_id):
    """Update a service request."""
    service = get_object_or_404(ServiceRequest, id=service_id)

    service.mark_in_progress()

    if request.method == "POST":
        # Extract form data first
        status = request.POST.get("status")

        # Set status BEFORE save to ensure timestamps are updated
        service.status = status

        # Now update other fields
        service.machine_id = request.POST.get("machine_id")
        service.machine_name = request.POST.get("machine")
        service.error_date = (
            parse_datetime(request.POST.get("error_date"))
            if request.POST.get("error_date")
            else None
        )
        service.requested_date = (
            parse_date(request.POST.get("requested_date"))
            if request.POST.get("requested_date")
            else None
        )
        service.schedule_date = (
            parse_datetime(request.POST.get("schedule_date"))
            if request.POST.get("schedule_date")
            else None
        )
        service.completed_date = (
            parse_date(request.POST.get("completed_date"))
            if request.POST.get("completed_date")
            else None
        )
        service.machine_status = request.POST.get("machine_status")
        service.priority = request.POST.get("priority")
        service.comments = request.POST.get("comments", "")

        uploaded_file = request.FILES.get("file")
        if uploaded_file:
            service.image = uploaded_file  # correct field name

        # ✅ Save only after status is set and all fields updated
        service.save()

        return redirect(f"/servicepage/?selected={service.id}")

    # GET request
    return render(request, "servicerequest/updateservice.html", {"service": service})


def clear_service_request(request, service_id):
    """Clear a service request and manage related tasks/images."""
    service = get_object_or_404(ServiceRequest, id=service_id)

    if request.method == "POST":
        form_type = request.POST.get("form_type")
        print(form_type, "typeeeeeeeeeeeeeeeeeeeeeee")

        if form_type == "task_form":
            end_date_str = request.POST.get("end_date")
            start_date_str = request.POST.get("start_date")
            status_after = request.POST.get("status_after")
            total_hours = float(request.POST.get("total_hours") or 0)
            description = request.POST.get("description")
            comments = request.POST.get("comments")

            try:
                start_date = datetime.strptime(start_date_str, "%Y-%m-%d %H:%M")
                end_date = datetime.strptime(end_date_str, "%Y-%m-%d %H:%M")

                task = ServiceTask.objects.create(
                    service_request=service,
                    start_date=start_date,
                    end_date=end_date,
                    status_before=service.machine_status,
                    status_after=status_after,
                    total_hours=total_hours,
                    description=description,
                    comments=comments,
                )
                print("Task saved:", task)
                messages.success(request, "Service task saved successfully.")

            except:
                messages.error(request, "Unexpected error: " + traceback.format_exc())
                print("GENERAL ERROR:", traceback.format_exc())

            return redirect("clear_service_request", service_id=service_id)

        if form_type == "image_form":
            tasks = ServiceTask.objects.filter(service_request=service)
            images_uploaded = request.FILES.getlist("images")
            last_task = tasks.last()
            if not last_task:
                messages.error(request, "No service task found to attach images.")
                return redirect("clear_service_request", service_id=service_id)

            for img in images_uploaded:
                ServiceTaskImage.objects.create(service_task=last_task, image=img)

            messages.success(request, "Image(s) uploaded.")
            return redirect("clear_service_request", service_id=service_id)

        if form_type == "clear_request_form":
            tasks = ServiceTask.objects.filter(service_request=service)
            total_duration = tasks.aggregate(total=Sum("total_hours"))["total"] or 0
            latest_end_date = tasks.aggregate(latest=Max("end_date"))["latest"]

            service.duration = total_duration
            service.completed_date = latest_end_date.date() if latest_end_date else None
            service.status = "Completed"
            service.save()  # Let model auto-set completed_at

            print("TASK COUNT:", tasks.count())
            messages.success(request, "Service request cleared and duration updated.")
            return redirect("clear_service_request", service_id=service.id)

    # Fetch updated tasks and images for GET and final render
    tasks = ServiceTask.objects.filter(service_request=service)
    print("RENDER TASK COUNT:", tasks.count())
    images = ServiceTaskImage.objects.filter(service_task__service_request=service)

    return render(
        request,
        "servicerequest/updateservice.html",
        {
            "service": service,
            "tasks": tasks,
            "images": images,
        },
    )


def delete_service_task(request, task_id):
    """Delete a service Task."""

    task = get_object_or_404(ServiceTask, id=task_id)
    service_id = task.service_request.id  # if task is linked via FK
    task.delete()
    messages.success(request, "Task deleted successfully.")
    return redirect("clear_service_request", service_id=service_id)


def convert_time_to_decimal(time_str):
    """Convert time string (HH:MM) to decimal hours."""
    try:
        hours, minutes = map(int, time_str.split(":"))
        return round(hours + minutes / 60, 2)
    except ValueError:
        return None


def add_service_request(request):
    """Add a new service request."""
    if request.method == "POST":
        machine_id = request.POST.get("machine_id")
        machine_name = request.POST.get("machine_name")
        error_date = request.POST.get("error_date")
        schedule_date = request.POST.get("schedule_date")
        machine_status = request.POST.get("machine_status")
        priority = request.POST.get("priority")
        comments = request.POST.get("comments")
        image = request.FILES.get("image")
        image_file = None
        if image:
            fs = FileSystemStorage()
            image_file = fs.save(image.name, image)

        # Auto-generate service number
        last_service = (
            ServiceRequest.objects.annotate(
                num_part=Cast(Substr("service_number", 4), IntegerField())
            )
            .order_by("-num_part")
            .first()
        )

        if last_service and last_service.service_number:
            last_num = int(last_service.service_number[3:])
        else:
            last_num = 0

        new_service_number = f"SR-{last_num + 1:04d}"

        try:
            ServiceRequest.objects.create(
                service_number=new_service_number,
                machine_id=machine_id,
                machine_name=machine_name,
                error_date=error_date,
                requested_date=timezone.now().date(),
                schedule_date=schedule_date,
                priority=priority,
                status="Created",
                image=image_file,
                comments=comments,
                machine_status=machine_status,
            )
            print("FILES:", request.FILES)
            print("IMAGE:", request.FILES.get("image"))
            return redirect("service_request_list")
        except:
            messages.error(
                request, f"Error creating service request: {traceback.format_exc()}"
            )
            return render(
                request,
                "servicerequest/add_service_request.html",
                {"error_message": traceback.format_exc()},
            )

    return render(
        request,
        "servicerequest/add_service_request.html",
        {"today_date": timezone.now().date().strftime("%Y-%m-%d")},
    )


def chart(request):
    """Display power consumption chart for selected assets."""
    machines = Asset.objects.all()  # ✅ use assets instead of Machine
    chart_data = []
    date_list = []

    selected_machines = request.GET.getlist("machine_id")
    from_date = request.GET.get("from_date")
    to_date = request.GET.get("to_date")

    if selected_machines and from_date and to_date:
        from_date = parse_date(from_date)
        to_date = parse_date(to_date)

        date_range = PowerConsumption.objects.filter(
            machine__machine_id__in=selected_machines,  # ✅ match on machine_id
            date__range=(from_date, to_date),
        ).order_by("date")

        unique_dates = sorted(set(p.date for p in date_range))
        date_list = [d.strftime("%Y-%m-%d") for d in unique_dates]

        for machine_id in selected_machines:
            machine_data = []
            for d in unique_dates:
                pc = date_range.filter(
                    machine__machine_id=machine_id, date=d
                ).aggregate(total=Sum("power_kwh"))["total"]
                machine_data.append(pc if pc else 0)

            chart_data.append({"name": machine_id, "data": machine_data})

    context = {
        "machines": machines,
        "date_list": json.dumps(date_list),
        "chart_data": json.dumps(chart_data),
    }
    return render(request, "powerconsumption/chart.html", context)


def checklist_summary_view(request):
    # Get latest submission date for each machine
    latest_per_machine = ChecklistSubmission.objects.values("machine").annotate(
        latest_date=Max("submitted_at")
    )

    # Build a subquery to get the latest ChecklistSubmission ID for each machine
    subquery = ChecklistSubmission.objects.filter(
        machine=OuterRef("machine"), submitted_at=OuterRef("latest_date")
    ).values("id")[:1]

    # Filter latest ChecklistSubmissions by their IDs
    latest_ids = [
        ChecklistSubmission.objects.filter(
            machine_id=entry["machine"], submitted_at=entry["latest_date"]
        )
        .values_list("id", flat=True)
        .first()
        for entry in latest_per_machine
    ]

    latest_submissions = (
        ChecklistSubmission.objects.filter(id__in=latest_ids)
        .select_related("machine")
        .order_by("-submitted_at")
    )

    return render(
        request, "checklist/checklist.html", {"submissions": latest_submissions}
    )


@login_required
def view_all_checklists(request, machine_id):
    machine = get_object_or_404(Asset, id=machine_id)
    submissions = ChecklistSubmission.objects.filter(machine=machine).order_by(
        "-submitted_at"
    )
    return render(
        request,
        "checklist/machine_checklist_detail.html",
        {"machine": machine, "submissions": submissions},
    )


def machine_checklist_history(request, machine_id):
    machine = get_object_or_404(Asset, machine_id__iexact=machine_id)
    submissions = ChecklistSubmission.objects.filter(machine=machine).order_by(
        "-submitted_at"
    )

    return render(
        request,
        "checklist/machine_checklist_detail.html",
        {
            "machine": machine,
            "submissions": submissions,
        },
    )


@login_required
def checklist_detail(request, checklist_id):
    submission = get_object_or_404(ChecklistSubmission, id=checklist_id)
    items = ChecklistItem.objects.filter(submission=submission)
    machine = submission.machine

    # Create a dictionary of label → example image
    templates = ChecklistTemplate.objects.filter(machine_type=machine.machine_type)
    label_to_image = {
        template.label: template.example_image.url
        for template in templates
        if template.example_image
    }

    return render(
        request,
        "checklist/checklist_detail.html",
        {
            "s": submission,
            "items": items,
            "machine": machine,
            "label_to_image": label_to_image,
        },
    )


def get_machine_details(request):
    qr = request.GET.get("qr")

    try:
        asset = Asset.objects.get(machine_id__iexact=qr)
    except Asset.DoesNotExist:
        return JsonResponse({"success": False})

    templates = ChecklistTemplate.objects.filter(machine_type=asset.machine_type)

    labels_with_images = []
    for template in templates:
        image_url = (
            request.build_absolute_uri(template.example_image.url)
            if template.example_image
            else None
        )

        labels_with_images.append(
            {
                "label": template.label,
                "image_url": image_url,
            }
        )

    return JsonResponse(
        {
            "success": True,
            "machine_id": asset.machine_id,
            "machine_type": asset.machine_type,
            "checklist_labels": labels_with_images,
        }
    )


def edit_checklist(request, checklist_id):
    submission = get_object_or_404(ChecklistSubmission, id=checklist_id)
    items = ChecklistItem.objects.filter(submission=submission)
    machine = submission.machine

    # Map label -> example image URL
    templates = ChecklistTemplate.objects.filter(machine_type=machine.machine_type)
    label_to_image = {
        t.label: t.example_image.url
        for t in ChecklistTemplate.objects.filter(
            machine_type=submission.machine.machine_type
        )
        if t.example_image
    }

    if request.method == "POST":
        for idx, item in enumerate(items, start=1):
            value = request.POST.get(f"value_{idx}", "")
            is_na = request.POST.get(f"is_na_{idx}") == "on"
            image = request.FILES.get(f"image_{idx}")
            item.value = value
            item.is_na = is_na
            if image:
                item.image = image
            item.save()

        return redirect("checklist_detail", checklist_id=submission.id)

    return render(
        request,
        "checklist/edit_checklist.html",
        {
            "s": submission,
            "items": items,
            "label_to_image": label_to_image,
        },
    )


def checklist_operator(request):
    """Render the checklist operator screen."""
    return render(request, "checklistoperator/checklist_operator_screen.html")


def checklist_template_admin(request):
    return render(request, "checklistoperator/adminchecklist.html")


def get_checklist_template(request):
    machine_type = request.GET.get("machine_type")
    labels = list(
        ChecklistTemplate.objects.filter(machine_type=machine_type).values_list(
            "label", flat=True
        )
    )
    return JsonResponse({"success": True, "labels": labels})


@csrf_exempt
def save_checklist_template(request):
    if request.method == "POST":
        machine_type = request.POST.get("machine_type")
        labels = request.POST.getlist("labels[]")
        images = request.FILES.getlist("images[]")

        # Optional: Reset old entries
        ChecklistTemplate.objects.filter(machine_type=machine_type).delete()

        for i, label in enumerate(labels):
            image = images[i] if i < len(images) else None
            ChecklistTemplate.objects.create(
                machine_type=machine_type, label=label, example_image=image
            )

        return JsonResponse({"status": "success"})


@csrf_exempt
def submit_checklist(request):
    """Handle checklist form submission from the operator side."""
    if request.method == "POST":
        operator_qr = request.POST.get("operatorQR")
        machine_qr = request.POST.get("machineQR")

        # Get the corresponding Asset object using machine_qr
        try:
            asset = Asset.objects.get(machine_id__iexact=machine_qr)
        except Asset.DoesNotExist:
            # Optional: return error or handle fallback
            return redirect("checklist_operator")  # or show error page

        submission = ChecklistSubmission.objects.create(
            operator_qr=operator_qr,
            machine=asset,  # Use FK here
        )

        index = 0
        while f"label_{index}" in request.POST:
            label = request.POST.get(f"label_{index}")
            value = request.POST.get(f"value_{index}")
            is_na = request.POST.get(f"na_{index}") == "true"
            image_file = request.FILES.get(f"image_{index}")

            ChecklistItem.objects.create(
                submission=submission,
                label=label,
                value=value,
                is_na=is_na,
                image=image_file,
            )
            index += 1

        return redirect("checklist_operator")

    return render(request, "checklistoperator/checklist_operator_screen.html")


@login_required
def approve_checklist(request, checklist_id):
    """Mark a checklist as approved by the current user."""
    checklist = get_object_or_404(ChecklistSubmission, id=checklist_id)
    checklist.approved_by = request.user
    checklist.approved_date = timezone.now()
    checklist.save()
    return redirect("checklist_detail", checklist_id=checklist.id)


def delete_checklist(request, checklist_id):
    """Delete a specific checklist submission."""
    submission = get_object_or_404(ChecklistSubmission, id=checklist_id)
    submission.delete()
    messages.success(request, "Checklist submission deleted successfully.")
    return redirect("checklist_report")


def tool_list(request):
    """Display the list of calibration tools."""
    tools = CalibrationTool.objects.all()
    return render(request, "calibration/tool_list.html", {"tools": tools})


def get_tool_info(request):
    """Return tool info and last calibration date as JSON."""
    tool_id = request.GET.get("tool_id")
    try:
        tool = CalibrationTool.objects.get(tool_id=tool_id)
        last_calibration = (
            ToolCalibration.objects.filter(tool=tool)
            .order_by("-calibration_date")
            .first()
        )

        return JsonResponse(
            {
                "exists": True,
                "purchase_date": tool.purchase_date.strftime("%Y-%m-%d"),
                "last_calibration_date": (
                    last_calibration.calibration_date.strftime("%Y-%m-%d")
                    if last_calibration
                    else ""
                ),
                "actual_calibration_date": (
                    tool.actual_calibration_date.strftime("%Y-%m-%d")
                    if tool.actual_calibration_date
                    else ""
                ),
            }
        )
    except CalibrationTool.DoesNotExist:
        return JsonResponse({"exists": False})


@csrf_exempt
def add_tool(request):
    """Add a new calibration tool."""
    if request.method == "POST":
        tool_id = request.POST.get("tool_id")

        if CalibrationTool.objects.filter(tool_id=tool_id).exists():
            messages.error(request, f"Tool ID '{tool_id}' already exists.")
            return redirect("add_tool")

        # Create the tool
        CalibrationTool.objects.create(
            tool_name=request.POST.get("tool_name"),
            tool_id=tool_id,
            purchase_date=request.POST.get("purchase_date"),
            calibration_frequency=request.POST.get("calibration_frequency"),
            calibration_unit=request.POST.get("calibration_unit"),
            next_calibration_date=request.POST.get("calibration_date"),
        )
        return redirect("tool_list")
    return render(request, "calibration/add_tool_calibration.html")


def view_tool(request, tool_id):
    """View details of a specific calibration tool and its latest calibration."""
    tool = get_object_or_404(CalibrationTool, id=tool_id)
    latest_calibration = (
        ToolCalibration.objects.filter(tool=tool).order_by("-calibration_date").first()
    )
    return render(
        request,
        "calibration/view_tool.html",
        {"tool": tool, "calibration": latest_calibration},
    )


def edit_tool(request, tool_id):
    """Edit an existing calibration tool."""
    tool = get_object_or_404(CalibrationTool, id=tool_id)

    if request.method == "POST":
        tool.tool_name = request.POST.get("tool_name")
        tool.tool_id = request.POST.get("tool_id")

        # Safely parse purchase date from string to date object
        purchase_date_str = request.POST.get("purchase_date")
        tool.purchase_date = datetime.strptime(purchase_date_str, "%Y-%m-%d").date()

        tool.calibration_frequency = int(request.POST.get("calibration_frequency"))
        tool.calibration_unit = request.POST.get("calibration_unit")

        # Save the auto-calculated calibration date from form (readonly field)
        calibration_date_str = request.POST.get("calibration_date")
        if calibration_date_str:
            tool.calibration_date = datetime.strptime(
                calibration_date_str, "%Y-%m-%d"
            ).date()
        else:
            tool.calibration_date = None

        # Calculate and set the next calibration date again (if needed)
        freq = tool.calibration_frequency
        unit = tool.calibration_unit
        if unit == "days":
            tool.next_calibration_date = tool.purchase_date + timedelta(days=freq)
        elif unit == "months":
            tool.next_calibration_date = tool.purchase_date + relativedelta(months=freq)
        elif unit == "years":
            tool.next_calibration_date = tool.purchase_date + relativedelta(years=freq)
        else:
            tool.next_calibration_date = None

        tool.save()
        return redirect("tool_list")

    return render(request, "calibration/edit_tool.html", {"tool": tool})


def delete_tool(request, tool_id):
    """Delete a calibration tool."""
    tool = get_object_or_404(CalibrationTool, id=tool_id)
    tool.delete()
    return redirect("tool_list")


def add_calibration_detail(request, tool_id):
    """Add or view calibration details for a specific tool."""
    tool = get_object_or_404(CalibrationTool, id=tool_id)

    if request.method == "POST":
        calibrated_by = request.POST["calibrated_by"]
        calibration_date = request.POST.get("calibration_date")
        next_date = request.POST["next_calibration_date"]
        location = request.POST["location"]
        remarks = request.POST.get("remarks", "")
        image = request.FILES.get("calibration_image", None)

        ToolCalibration.objects.create(
            tool=tool,
            calibrated_by=calibrated_by,
            calibration_date=calibration_date,
            next_calibration_date=next_date,
            location=location,
            remarks=remarks,
            image=image,
        )

        # ✅ Update the actual_calibration_date in the tool
        tool.actual_calibration_date = calibration_date
        tool.save(update_fields=["actual_calibration_date"])

        return redirect("add_calibration", tool_id=tool.id)

    calibrations = ToolCalibration.objects.filter(tool=tool).order_by("-created_at")
    return render(
        request,
        "calibration/calibrationdetails.html",
        {"tool": tool, "calibrations": calibrations},
    )


def get_calibration_frequency(request):
    """Return calibration frequency and unit for a tool as JSON."""
    tool_id = request.GET.get("tool_id")
    try:
        tool = CalibrationTool.objects.get(tool_id=tool_id)
        return JsonResponse(
            {"frequency": tool.calibration_frequency, "unit": tool.calibration_unit}
        )
    except CalibrationTool.DoesNotExist:
        return JsonResponse({"error": "Tool not found"}, status=404)


def delete_calibration(request, cal_id):
    """Delete a calibration record."""
    cal = get_object_or_404(ToolCalibration, id=cal_id)
    cal.delete()
    return redirect(
        "add_calibration", tool_id=cal.tool.id
    )  # or wherever you're returning to


def predict_machine_failure(request):
    """Predict machine failure based on recent power usage."""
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
