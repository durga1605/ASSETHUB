"""Django views for machine details management, including file uploads and listing."""

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from ..models.asset import MachineFile, Asset


@login_required
def operator_machine_upload(request):
    """View to handle machine details upload by operators, including file handling."""
    if request.method == "POST":
        operator_id = request.POST.get("operator_id")
        machine_model_no = request.POST.get("machine_model_no")
        files = request.FILES.getlist("documents")

        submission = Asset.objects.create(
            operator_id=operator_id, machine_model_no=machine_model_no
        )

        for f in files:
            MachineFile.objects.create(submission=submission, file=f)

        messages.success(request, "Documents uploaded successfully")
        return redirect("operator_machine_list")

    return render(request, "machine_details/machine_save.html")


@login_required
def operator_machine_list(request):
    """View to list machine details submissions by operators, including associated files."""
    submissions = Asset.objects.prefetch_related("files").order_by("-created_at")
    return render(
        request, "machine_details/machine_list.html", {"submissions": submissions}
    )


def submission_files(request, submission_id):
    """AJAX view to fetch files associated with a specific machine details submission."""
    submission = get_object_or_404(Asset, id=submission_id)

    files = submission.files.all()

    data = {
        "files": [
            {
                "name": f.file.name.split("/")[-1],
                "url": f.file.url,
            }
            for f in files
        ]
    }

    return JsonResponse(data)
