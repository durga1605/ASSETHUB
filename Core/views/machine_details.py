from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from ..models import MachineFile, Asset
from django.http import JsonResponse


@login_required
def operator_machine_upload(request):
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
    submissions = Asset.objects.prefetch_related("files").order_by("-created_at")
    return render(
        request, "machine_details/machine_list.html", {"submissions": submissions}
    )


def submission_files(request, submission_id):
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
