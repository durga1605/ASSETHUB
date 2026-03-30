"""Views for service request management, status, and task operations."""

import traceback
from datetime import datetime

from django.contrib import messages
from django.contrib.auth import logout
from django.core.files.storage import FileSystemStorage
from django.db.models import Count, IntegerField, Max, Sum
from django.db.models.functions import Cast, Substr, TruncMonth
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.dateparse import parse_date, parse_datetime
from django.utils.timezone import localtime, make_aware, now

from Accounts.models import Employee

from ..models import ServiceRequest, ServiceTask, ServiceTaskImage, AssetLogs
from Core.utils.createLog import CreateLog


def service_request_list(request):
    """List all service requests, with optional search by machine ID."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role == "2":
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
        else:
            plant_filter = {"plant": employee.plant}
        search_query = request.GET.get("search", "")

        if search_query:
            services = ServiceRequest.objects.filter(
                **plant_filter, machine_id__icontains=search_query
            ).order_by("-requested_date")
        else:
            services = ServiceRequest.objects.filter(**plant_filter).order_by(
                "-requested_date"
            )

        selected_id = request.GET.get("selected")
        selected_service = None

        if selected_id:
            selected_service = ServiceRequest.objects.filter(
                **plant_filter, id=selected_id
            ).first()

        return render(
            request,
            "servicerequest/service.html",
            {
                "services": services,
                "selected_service": selected_service,
                "search_query": search_query,
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


def service_status_chart(request):
    """Render service status chart for the current year."""
    employee = Employee.objects.get(employee_code=request.user)
    selected_plant = request.session.get("selected_plant")
    if selected_plant:
        plant_filter = {"plant__code": selected_plant}
    else:
        plant_filter = {"plant": employee.plant}
    current_year = now().year  # or hardcode to 2025 if needed

    # ✅ Filter by current year
    service_data = (
        ServiceRequest.objects.filter(**plant_filter, requested_date__year=current_year)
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
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        service = get_object_or_404(ServiceRequest, id=service_id)

        service.mark_in_progress()

        return render(request, "servicerequest/viewservice.html", {"service": service})
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


def edit_service(request, service_id):
    """Edit a service request."""
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        service = get_object_or_404(ServiceRequest, id=service_id)

        if service.status == "Completed":
            messages.warning(
                request, "This service request is completed and cannot be edited."
            )
            return redirect("service_request_list")

        if request.method == "POST":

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
                CreateLog(
                    request, "2", f"Invalid date format in service edit: {str(e)}"
                )
                messages.error(request, "Invalid date/time format.")
                return redirect(
                    f"{reverse('service_request_list')}?selected={service.id}"
                )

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

            service.save()

            return redirect(f"{reverse('service_request_list')}?selected={service.id}")

        return render(request, "servicerequest/editservice.html", {"service": service})
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


def delete_service(request, service_id):
    """Delete a service request."""
    try:
        service = ServiceRequest.objects.get(id=service_id)
        service.delete()
        CreateLog(request, "1", f"Deleted service request ID: {service_id}")
        messages.success(request, "Service request deleted successfully.")
    except ServiceRequest.DoesNotExist:
        CreateLog(request, "2", f"Service request not found for deletion: {service_id}")
        messages.error(
            request, "Service request does not exist or has already been deleted."
        )
    return redirect("service_request_list")


def update_service(request, service_id):
    """Update a service request."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role == "2":
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
        else:
            plant_filter = {"plant": employee.plant}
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

        tasks = ServiceTask.objects.filter(**plant_filter, service_request=service)
        images = ServiceTaskImage.objects.filter(
            **plant_filter, service_task__service_request=service
        )

        return render(
            request,
            "servicerequest/updateservice.html",
            {
                "service": service,
                "tasks": tasks,
                "images": images,
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


def clear_service_request(request, service_id):
    """Clear a service request and manage related tasks/images."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role == "2":
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
        else:
            plant_filter = {"plant": employee.plant}
        service = get_object_or_404(ServiceRequest, id=service_id)

        # Only mark in progress if required
        if service.status == "Created" and not service.in_progress_at:
            service.mark_in_progress()
            service.refresh_from_db()

        if request.method == "POST":
            form_type = request.POST.get("form_type")

            if form_type == "task_form":
                try:
                    start_date = service.in_progress_at
                    end_date_str = request.POST.get("end_date")
                    end_date = make_aware(
                        datetime.strptime(end_date_str, "%Y-%m-%d %H:%M")
                    )
                    status_after = request.POST.get("status_after")
                    total_hours = float(request.POST.get("total_hours") or 0)
                    description = request.POST.get("description")
                    comments = request.POST.get("comments")

                    ServiceTask.objects.create(
                        plant=employee.plant,
                        service_request=service,
                        start_date=start_date,
                        end_date=end_date,
                        status_before=service.machine_status,
                        status_after=status_after,
                        total_hours=total_hours,
                        description=description,
                        comments=comments,
                    )

                    CreateLog(
                        request,
                        "1",
                        f"Created service task for service ID: {service_id}",
                    )
                    messages.success(request, "Service task saved successfully.")
                except:
                    CreateLog(
                        request,
                        "2",
                        f"Failed to create service task for service ID {service_id}: {traceback.format_exc()}",
                    )
                    messages.error(
                        request, "Unexpected error: " + traceback.format_exc()
                    )

                return redirect("clear_service_request", service_id=service_id)

            if form_type == "image_form":
                tasks = ServiceTask.objects.filter(
                    **plant_filter, service_request=service
                )
                last_task = tasks.last()

                if not last_task:
                    messages.error(
                        request,
                        "No task found to attach images. Please add a service task first.",
                    )
                    return redirect("clear_service_request", service_id=service_id)

                images_uploaded = request.FILES.getlist("images")
                for img in images_uploaded:
                    ServiceTaskImage.objects.create(
                        plant=employee.plant, service_task=last_task, image=img
                    )

                messages.success(request, "Image(s) uploaded.")
                return redirect("clear_service_request", service_id=service_id)

            if form_type == "clear_request_form":
                tasks = ServiceTask.objects.filter(
                    **plant_filter, service_request=service
                )
                total_duration = tasks.aggregate(total=Sum("total_hours"))["total"] or 0
                latest_end_date = tasks.aggregate(latest=Max("end_date"))["latest"]

                service.duration = total_duration
                service.completed_date = (
                    latest_end_date.date() if latest_end_date else None
                )
                service.status = "Completed"
                service.save()

                return redirect("clear_service_request", service_id=service.id)

        # GET method - render page
        tasks = ServiceTask.objects.filter(**plant_filter, service_request=service)
        images = ServiceTaskImage.objects.filter(
            **plant_filter, service_task__service_request=service
        )

        return render(
            request,
            "servicerequest/updateservice.html",
            {
                "service": service,
                "tasks": tasks,
                "images": images,
                "start_date": service.in_progress_at,
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


def delete_service_task(request, task_id):
    """Delete a service Task."""

    try:
        task = get_object_or_404(ServiceTask, id=task_id)
        service_id = task.service_request.id  # if task is linked via FK
        task.delete()
        CreateLog(request, "1", f"Deleted service task ID: {task_id}")
        return redirect("clear_service_request", service_id=service_id)
    except Exception as e:
        CreateLog(request, "2", f"Failed to delete service task ID {task_id}: {str(e)}")
        raise


def convert_time_to_decimal(time_str):
    """Convert time string (HH:MM) to decimal hours."""
    try:
        hours, minutes = map(int, time_str.split(":"))
        return round(hours + minutes / 60, 2)
    except ValueError:
        return None


def add_service_request(request):
    """Add a new service request."""
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        if user_role == "2":
            if not selected_plant:
                return redirect("select_plant")

            plant_filter = {"plant__code": selected_plant}
        else:
            plant_filter = {"plant": employee.plant}
        if request.method == "POST":
            try:
                machine_id = request.POST.get("machine_id")
                machine_name = request.POST.get("machine_name")
                error_date = request.POST.get("error_date")
                schedule_date = request.POST.get("schedule_date")
                machine_status = request.POST.get("machine_status")
                priority = request.POST.get("priority")
                comments = request.POST.get("comments")
                image = request.FILES.get("image")

                # Auto-generate service number
                last_service = (
                    ServiceRequest.objects.annotate(
                        num_part=Cast(Substr("service_number", 4), IntegerField())
                    )
                    .filter(**plant_filter)
                    .order_by("-num_part")
                    .first()
                )
                last_num = (
                    int(last_service.service_number[3:])
                    if last_service and last_service.service_number
                    else 0
                )
                new_service_number = f"SR-{last_num + 1:04d}"

                ServiceRequest.objects.create(
                    plant=employee.plant,
                    service_number=new_service_number,
                    machine_id=machine_id,
                    machine_name=machine_name,
                    error_date=error_date,
                    requested_date=now().date(),
                    schedule_date=schedule_date,
                    priority=priority,
                    status="Created",
                    image=image,
                    comments=comments,
                    machine_status=machine_status,
                )

                CreateLog(request, "1", f"Added service request {new_service_number}")
                return redirect("addservicerequest")
            except Exception as e:
                CreateLog(request, "2", f"Failed to add service request: {str(e)}")
                raise

        return render(
            request,
            "servicerequest/add_service_request.html",
            {
                "today_date": now().date(),
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")
