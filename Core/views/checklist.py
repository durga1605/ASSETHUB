"""Views for checklist submission, approval, and template management."""

from django.shortcuts import redirect, render, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Max, OuterRef
from django.http import JsonResponse
from django.utils import timezone
from django.contrib.auth import logout

from Accounts.models import Employee
from Core.utils.createLog import CreateLog
from ..models.extra import AssetLogs
from ..models.asset import MachineMaster
from ..models.checklist import (
    ChecklistSubmission,
    ChecklistItem,
    ChecklistTemplate,
)


@login_required(login_url="signin")
def checklist_summary_view(request):
    """Display summary of latest checklist submissions per machine."""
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
        # Get latest submission date for each machine
        latest_per_machine = (
            ChecklistSubmission.objects.filter(**plant_filter)
            .values("machine")
            .annotate(latest_date=Max("submitted_at"))
        )

        # Build a subquery to get the latest ChecklistSubmission ID for each machine
        ChecklistSubmission.objects.filter(
            **plant_filter,
            machine=OuterRef("machine"),
            submitted_at=OuterRef("latest_date"),
        ).values("id")[:1]

        # Filter latest ChecklistSubmissions by their IDs
        latest_ids = [
            ChecklistSubmission.objects.filter(
                **plant_filter,
                machine_id=entry["machine"],
                submitted_at=entry["latest_date"],
            )
            .values_list("id", flat=True)
            .first()
            for entry in latest_per_machine
        ]

        latest_submissions = (
            ChecklistSubmission.objects.filter(**plant_filter, id__in=latest_ids)
            .select_related("machine")
            .order_by("-submitted_at")
        )

        return render(
            request,
            "checklist/checklist.html",
            {"submissions": latest_submissions, "page_title": "Checklist"},
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


@login_required(login_url="signin")
def view_all_checklists(request, machine_id):
    """View all checklists for a specific machine."""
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
        machine = get_object_or_404(MachineMaster, id=machine_id)
        submissions = ChecklistSubmission.objects.filter(
            **plant_filter, machine=machine
        ).order_by("-submitted_at")
        return render(
            request,
            "checklist/machine_checklist_detail.html",
            {
                "machine": machine,
                "submissions": submissions,
                "page_title": "Checklist",
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


@login_required(login_url="signin")
def machine_checklist_history(request, machine_id):
    """View checklist history for a machine."""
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
        machine = get_object_or_404(MachineMaster, machine_unique_id__iexact=machine_id)
        submissions = ChecklistSubmission.objects.filter(
            **plant_filter, machine=machine
        ).order_by("-submitted_at")

        return render(
            request,
            "checklist/machine_checklist_detail.html",
            {
                "machine": machine,
                "submissions": submissions,
                "page_title": "Checklist",
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


@login_required
def checklist_detail(request, checklist_id):
    """View details of a checklist submission."""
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

        submission = get_object_or_404(ChecklistSubmission, id=checklist_id)
        items = ChecklistItem.objects.filter(**plant_filter, submission=submission)
        machine = submission.machine

        # Create a dictionary of label → example image
        templates = ChecklistTemplate.objects.filter(
            machine_type__iexact=machine.machine_name
        )
        label_to_image = {
            template.label: template.example_image.url
            for template in templates
            if template.example_image
        }

        return render(
            request,
            "checklist/checklist_detail.html",
            {
                "page_title": "Checklist",
                "s": submission,
                "items": items,
                "machine": machine,
                "label_to_image": label_to_image,
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


def get_machine_details(request):
    """Return machine details and checklist labels as JSON."""
    employee = Employee.objects.get(employee_code=request.user)

    qr = request.GET.get("qr")

    try:
        machine = MachineMaster.objects.get(machine_unique_id__iexact=qr)
        CreateLog(request, "1", f"Retrieved machine details for QR: {qr}")
    except MachineMaster.DoesNotExist:
        CreateLog(request, "2", f"Machine not found for QR: {qr}")
        return JsonResponse({"success": False})

    machine_type = machine.machine_name

    templates = ChecklistTemplate.objects.filter(
        plant=employee.plant, machine_type__iexact=machine_type
    )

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
            "machine_id": machine.machine_unique_id,
            "machine_type": machine_type,
            "checklist_labels": labels_with_images,
        }
    )


@login_required(login_url="signin")
def edit_checklist(request, checklist_id):
    """Edit a checklist submission."""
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
        submission = get_object_or_404(ChecklistSubmission, id=checklist_id)
        items = ChecklistItem.objects.filter(**plant_filter, submission=submission)
        machine = submission.machine

        # Map label -> example image URL
        ChecklistTemplate.objects.filter(
            **plant_filter, machine_type__iexact=machine.machine_name
        )
        label_to_image = {
            t.label: t.example_image.url
            for t in ChecklistTemplate.objects.filter(
                plant=employee.plant,
                machine_type__iexact=submission.machine.machine_name,
            )
            if t.example_image
        }

        if request.method == "POST":
            try:
                for idx, item in enumerate(items, start=1):
                    value = request.POST.get(f"value_{idx}", "")
                    is_na = request.POST.get(f"is_na_{idx}") == "on"
                    image = request.FILES.get(f"image_{idx}")
                    item.value = value
                    item.is_na = is_na
                    if image:
                        item.image = image
                    item.save()

                CreateLog(
                    request, "1", f"Edited checklist submission ID: {checklist_id}"
                )
                return redirect("checklist_detail", checklist_id=submission.id)
            except Exception as e:
                CreateLog(
                    request,
                    "2",
                    f"Failed to edit checklist ID {checklist_id}: {str(e)}",
                )
                raise

        return render(
            request,
            "checklist/edit_checklist.html",
            {
                "s": submission,
                "items": items,
                "label_to_image": label_to_image,
                "page_title": "Checklist",
            },
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


def checklist_operator(request):
    """Render the checklist operator screen."""
    return render(request, "checklistoperator/checklist_operator_screen.html")


@login_required(login_url="signin")
def checklist_template_admin(request):
    """Render the checklist template admin screen."""
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        return render(
            request,
            "checklistoperator/adminchecklist.html",
            {"page_title": "Checklist"},
        )

    AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
    logout(request)
    return redirect("signin")


def get_machine_types(request):
    """Return machine types for the selected plant as JSON."""
    employee = Employee.objects.get(employee_code=request.user)
    selected_plant = request.session.get("selected_plant")
    if selected_plant:
        plant_filter = {"plant__code": selected_plant}
        print(selected_plant)
    else:
        plant_filter = {"plant": employee.plant}
    machine_types = (
        MachineMaster.objects.exclude(machine_name__isnull=True)
        .filter(**plant_filter)
        .exclude(machine_name__exact="")
        .values_list("machine_name", flat=True)
        .distinct()
        .order_by("machine_name")
    )

    return JsonResponse({"status": "success", "machine_types": list(machine_types)})


def get_checklist_template(request):
    """Return checklist template labels for a machine type as JSON."""
    employee = Employee.objects.get(employee_code=request.user)

    machine_type = request.GET.get("machine_type")
    labels = list(
        ChecklistTemplate.objects.filter(
            plant=employee.plant, machine_type__iexact=machine_type
        ).values_list("label", flat=True)
    )
    return JsonResponse({"success": True, "labels": labels})


def save_checklist_template(request):
    """Save checklist template for a machine type."""
    employee = Employee.objects.get(employee_code=request.user)

    if request.method == "POST":
        try:
            machine_type = request.POST.get("machine_type")
            labels = request.POST.getlist("labels[]")
            images = request.FILES.getlist("images[]")

            # Optional: Reset old entries
            ChecklistTemplate.objects.filter(
                plant=employee.plant, machine_type__iexact=machine_type
            ).delete()

            for i, label in enumerate(labels):
                image = images[i] if i < len(images) else None
                ChecklistTemplate.objects.create(
                    plant=employee.plant,
                    machine_type=machine_type,
                    label=label,
                    example_image=image,
                )

            CreateLog(
                request,
                "1",
                f"Saved checklist template for machine type: {machine_type}",
            )
            return JsonResponse({"status": "success"})
        except Exception as e:
            CreateLog(request, "2", f"Failed to save checklist template: {str(e)}")
            raise
    return JsonResponse({"error": "Invalid request"}, status=400)


def submit_checklist(request):
    """Handle checklist submission from the operator screen."""
    employee = Employee.objects.get(employee_code=request.user)

    if request.method == "POST":
        operator_qr = request.POST.get("operatorQR")
        machine_qr = request.POST.get("machineQR")

        try:
            machine = MachineMaster.objects.get(machine_unique_id__iexact=machine_qr)
            CreateLog(
                request,
                "1",
                f"Retrieved machine for checklist submission: {machine_qr}",
            )
        except MachineMaster.DoesNotExist:
            CreateLog(
                request,
                "2",
                f"Machine not found for checklist submission: {machine_qr}",
            )
            return redirect("checklist_operator")

        submission = ChecklistSubmission.objects.create(
            plant=employee.plant,
            operator_qr=operator_qr,
            machine=machine,
        )

        index = 0
        while f"label_{index}" in request.POST:
            label = request.POST.get(f"label_{index}")
            value = request.POST.get(f"value_{index}")
            is_na = request.POST.get(f"na_{index}") == "true"
            image_file = request.FILES.get(f"image_{index}")

            ChecklistItem.objects.create(
                plant=employee.plant,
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
    try:
        checklist = get_object_or_404(ChecklistSubmission, id=checklist_id)
        checklist.approved_by = request.user
        checklist.approved_date = timezone.now()
        checklist.save()
        CreateLog(request, "1", f"Approved checklist ID: {checklist_id}")
        return redirect("checklist_detail", checklist_id=checklist.id)
    except Exception as e:
        CreateLog(
            request, "2", f"Failed to approve checklist ID {checklist_id}: {str(e)}"
        )
        raise


def delete_checklist(request, checklist_id):
    """Delete a specific checklist submission."""
    try:
        submission = get_object_or_404(ChecklistSubmission, id=checklist_id)
        submission.delete()
        CreateLog(request, "1", f"Deleted checklist ID: {checklist_id}")
        messages.success(request, "Checklist submission deleted successfully.")
        return redirect("checklist_summary")
    except Exception as e:
        CreateLog(
            request, "2", f"Failed to delete checklist ID {checklist_id}: {str(e)}"
        )
        raise
