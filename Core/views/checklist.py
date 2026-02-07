"""Views for checklist submission, approval, and template management."""

from django.shortcuts import redirect, render, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Max, OuterRef
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from django.contrib.auth import logout

from Accounts.models import Employee
from ..models import (
    ChecklistItem,
    ChecklistSubmission,
    ChecklistTemplate,
    Asset,
    AssetLogs,
)


@login_required(login_url="signin")
def checklist_summary_view(request):
    """Display summary of latest checklist submissions per machine."""
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        # Get latest submission date for each machine
        latest_per_machine = ChecklistSubmission.objects.values("machine").annotate(
            latest_date=Max("submitted_at")
        )

        # Build a subquery to get the latest ChecklistSubmission ID for each machine
        ChecklistSubmission.objects.filter(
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
            request,
            "checklist/checklist.html",
            {"submissions": latest_submissions, "page_title": "Checklist"},
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


@login_required(login_url="signin")
def view_all_checklists(request, machine_id):
    """View all checklists for a specific machine."""
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        machine = get_object_or_404(Asset, id=machine_id)
        submissions = ChecklistSubmission.objects.filter(machine=machine).order_by(
            "-submitted_at"
        )
        return render(
            request,
            "checklist/machine_checklist_detail.html",
            {
                "machine": machine,
                "submissions": submissions,
                "page_title": "Checklist",
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


@login_required(login_url="signin")
def machine_checklist_history(request, machine_id):
    """View checklist history for a machine."""
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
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
                "page_title": "Checklist",
            },
        )
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


@login_required
def checklist_detail(request, checklist_id):
    """View details of a checklist submission."""
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        submission = get_object_or_404(ChecklistSubmission, id=checklist_id)
        items = ChecklistItem.objects.filter(submission=submission)
        machine = submission.machine

        # Create a dictionary of label → example image
        templates = ChecklistTemplate.objects.filter(
            machine_type__iexact=machine.machine_type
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
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


def get_machine_details(request):
    """Return machine details and checklist labels as JSON."""
    qr = request.GET.get("qr")

    try:
        asset = Asset.objects.get(machine_id__iexact=qr)
    except Asset.DoesNotExist:
        return JsonResponse({"success": False})

    templates = ChecklistTemplate.objects.filter(
        machine_type__iexact=asset.machine_type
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
            "machine_id": asset.machine_id,
            "machine_type": asset.machine_type,
            "checklist_labels": labels_with_images,
        }
    )


@login_required(login_url="signin")
def edit_checklist(request, checklist_id):
    """Edit a checklist submission."""
    user_role = Employee.objects.get(employee_code=request.user).role.role_id
    if user_role in ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]:
        submission = get_object_or_404(ChecklistSubmission, id=checklist_id)
        items = ChecklistItem.objects.filter(submission=submission)
        machine = submission.machine

        # Map label -> example image URL
        ChecklistTemplate.objects.filter(machine_type__iexact=machine.machine_type)
        label_to_image = {
            t.label: t.example_image.url
            for t in ChecklistTemplate.objects.filter(
                machine_type__iexact=submission.machine.machine_type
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
                "page_title": "Checklist",
            },
        )
    else:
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
    else:
        AssetLogs.log(request, "2", "Unauthorized access to create_ticket")
        logout(request)
        return redirect("signin")


def get_machine_types(request):
    # Fetch all machine types
    machine_types = Asset.objects.values_list("machine_type", flat=True)

    normalized = {}
    for mt in machine_types:
        if not mt:
            continue
        key = mt.strip().lower()  # normalize for duplicate check
        if key not in normalized:
            normalized[key] = mt.strip().upper()  # display format

    return JsonResponse(
        {"status": "success", "machine_types": sorted(normalized.values())}
    )


def get_checklist_template(request):
    """Return checklist template labels for a machine type as JSON."""
    machine_type = request.GET.get("machine_type")
    labels = list(
        ChecklistTemplate.objects.filter(machine_type__iexact=machine_type).values_list(
            "label", flat=True
        )
    )
    return JsonResponse({"success": True, "labels": labels})


@csrf_exempt
def save_checklist_template(request):
    """Save checklist template for a machine type."""
    if request.method == "POST":
        machine_type = request.POST.get("machine_type")
        labels = request.POST.getlist("labels[]")
        images = request.FILES.getlist("images[]")

        # Optional: Reset old entries
        ChecklistTemplate.objects.filter(machine_type__iexact=machine_type).delete()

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
    return redirect("checklist_summary")


@csrf_exempt
def save_checklist(request):
    import json

    data = json.loads(request.body)
    # Save checklist submission logic here
    return JsonResponse({"success": True})
