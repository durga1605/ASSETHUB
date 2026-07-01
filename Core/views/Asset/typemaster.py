"""Create a knowledge base collection for a machine type."""

import time

import requests
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST

from Accounts.models import Employee, Plant
from Core.models.extra import AssetLogs
from Core.utils.createLog import CreateLog

from ...models.asset import MachineTypeDocument, MachineTypeMaster

RPT_COLLECTION_TIMEOUT = (3, 6)
RPT_FILE_STATUS_MAX_WAIT = 15


def _get_plant_filter(employee, selected_plant):
    """Return plant filter dict based on user role."""
    if employee.role.role_id == "2":
        return {"plant__code": selected_plant} if selected_plant else {}
    return {"plant": employee.plant}


def _create_rpt_knowledge_collection(request, machine_type_name):
    """Create a knowledge base collection for a machine type."""
    headers_json = {
        "Authorization": f"Bearer {settings.RPT_API_TOKEN}",
        "Content-Type": "application/json",
    }

    create_collection_url = f"{settings.RPT_API_BASE_URL}/api/v1/knowledge/create"

    payload = {
        "name": f"MachineType-{machine_type_name}",
        "description": (f"Knowledge base for machine type " f"{machine_type_name}"),
    }

    create_error = None

    for attempt in range(1, 3):
        try:
            resp = requests.post(
                create_collection_url,
                headers=headers_json,
                json=payload,
                timeout=RPT_COLLECTION_TIMEOUT,
            )

            resp.raise_for_status()

            collection_response = resp.json()

            collection_id = collection_response.get("id")

            if collection_id:
                return collection_id

        except Exception as exc:
            create_error = exc

            if attempt < 2:
                time.sleep(10)  # nosemgrep

    raise RuntimeError(f"Collection creation failed: {create_error}")


# --------------------------------------------
# ADD YOUR EXISTING RPT FILE UPLOAD LOGIC HERE
# --------------------------------------------
RPT_FILE_UPLOAD_TIMEOUT = 8


def _wait_for_rpt_file_processed(file_id):
    """Poll RPT until file is processed or timeout."""
    headers = {"Authorization": f"Bearer {settings.RPT_API_TOKEN}"}
    status_url = f"{settings.RPT_API_BASE_URL}/api/v1/files/{file_id}"
    start_time = time.time()

    while True:
        try:
            status_resp = requests.get(
                status_url, headers=headers, timeout=RPT_ATTACH_TIMEOUT
            )
            status_resp.raise_for_status()
            status = status_resp.json().get("data", {}).get("status", "")
            if status in ("processed", "completed"):
                return True
        except requests.RequestException:
            pass

        if time.time() - start_time > RPT_FILE_STATUS_MAX_WAIT:
            return False

        time.sleep(10)  # nosemgrep


def _upload_file_to_rpt(request, uploaded_file):
    """upload to rpt"""
    headers = {"Authorization": f"Bearer {settings.RPT_API_TOKEN}"}

    if hasattr(uploaded_file, "seek"):
        uploaded_file.seek(0)

    response = requests.post(
        f"{settings.RPT_API_BASE_URL}/api/v1/files/",
        headers=headers,
        files={
            "file": (
                uploaded_file.name,
                uploaded_file.file,
                uploaded_file.content_type,
            )
        },
        timeout=RPT_FILE_UPLOAD_TIMEOUT,
    )

    response.raise_for_status()

    data = response.json()
    file_id = data.get("id")

    if not file_id:
        raise RuntimeError(
            f"File upload succeeded but no file_id returned. Response={data}"
        )

    return file_id


RPT_ATTACH_TIMEOUT = 10


def _attach_file_to_collection(request, collection_id, file_id):
    headers = {
        "Authorization": f"Bearer {settings.RPT_API_TOKEN}",
        "Content-Type": "application/json",
    }

    payload = {"file_id": file_id}
    attach_error = None

    for attempt in range(1, 3):
        try:
            response = requests.post(
                f"{settings.RPT_API_BASE_URL}/api/v1/knowledge/{collection_id}/file/add",
                headers=headers,
                json=payload,
                timeout=RPT_ATTACH_TIMEOUT,
            )

            if (
                response.status_code == 400
                and "content provided is empty" in response.text.lower()
            ):
                return {"skipped": True, "reason": "empty_content"}

            response.raise_for_status()
            return response.json()

        except Exception as exc:
            attach_error = exc
            if attempt < 2:
                time.sleep(attempt)

    raise RuntimeError(f"Attach to collection failed: {attach_error}")


def _remove_file_from_rpt(request, collection_id, file_id):
    """remove file from rpt"""
    headers = {
        "Authorization": f"Bearer {settings.RPT_API_TOKEN}",
        "Content-Type": "application/json",
    }

    response = requests.post(
        f"{settings.RPT_API_BASE_URL}/api/v1/knowledge/{collection_id}/file/remove",
        headers=headers,
        json={"file_id": file_id},
        timeout=RPT_ATTACH_TIMEOUT,
    )

    response.raise_for_status()

    return response.json()


@login_required(login_url="signin")
def view_machine_type_document(request, doc_id):
    """View a machine type document in the browser."""
    doc = get_object_or_404(MachineTypeDocument, id=doc_id)
    response = FileResponse(doc.file.open(), content_type=doc.file.content_type)
    response["Content-Disposition"] = f'inline; filename="{doc.file.name}"'
    return response


@login_required(login_url="signin")
def machine_type_documents_view(request, type_id):
    """View all documents for a machine type."""
    machine_type = get_object_or_404(MachineTypeMaster, id=type_id)
    documents = machine_type.documents.all()
    return render(
        request,
        "mbd_machine/machine_type_documents.html",
        {"machine_type": machine_type, "documents": documents},
    )


@login_required(login_url="signin")
def machine_type_documents_api(request, type_id):
    """API to get documents for a machine type in JSON format."""
    machine_type = get_object_or_404(MachineTypeMaster, id=type_id)
    documents = machine_type.documents.all()
    data = [
        {
            "id": doc.id,
            "file_name": doc.file_name,
            "url": doc.file.url,
        }
        for doc in documents
    ]
    return JsonResponse({"ok": True, "documents": data})


@login_required(login_url="signin")
@require_POST
def delete_machine_type_document(request, doc_id):
    """Delete a specific machine type document."""
    try:
        doc = get_object_or_404(MachineTypeDocument, id=doc_id)
        machine_type = doc.machine_type

        if machine_type.collection_id and doc.file_id:
            _remove_file_from_rpt(request, machine_type.collection_id, doc.file_id)

        doc.delete()
        return JsonResponse({"ok": True, "message": "Document deleted successfully."})
    except Exception as exc:
        return JsonResponse({"ok": False, "message": str(exc)}, status=500)


@login_required(login_url="signin")
def machine_type_master_view(request):
    """View and manage machine type master records."""
    employee = Employee.objects.get(employee_code=request.user)

    plant_filter = _get_plant_filter(
        employee,
        request.session.get("selected_plant"),
    )

    if request.method == "POST":

        name = (
            request.POST.get(
                "name",
                "",
            )
            .strip()
            .upper()
        )

        documents = request.FILES.getlist("document")
        if not name:
            return JsonResponse(
                {
                    "ok": False,
                    "message": "Name is required.",
                },
                status=400,
            )

        if not documents:
            return JsonResponse(
                {
                    "ok": False,
                    "message": "At least one document is required.",
                },
                status=400,
            )

        if MachineTypeMaster.objects.filter(
            **plant_filter,
            name=name,
        ).exists():
            return JsonResponse(
                {
                    "ok": False,
                    "message": "Machine type already exists.",
                },
                status=400,
            )

        assigned_plant = (
            employee.plant
            if employee.role.role_id != "2"
            else Plant.objects.filter(
                code=request.session.get("selected_plant")
            ).first()
        )

        try:

            # Create Collection
            collection_id = _create_rpt_knowledge_collection(
                request,
                name,
            )
            # Create Machine Type
            machine_type = MachineTypeMaster.objects.create(
                plant=assigned_plant,
                name=name,
                collection_id=collection_id,
            )

            # Upload Files
            for doc in documents:
                file_id = _upload_file_to_rpt(request, doc)
                _wait_for_rpt_file_processed(file_id)
                _attach_file_to_collection(request, collection_id, file_id)
                if hasattr(doc, "seek"):
                    doc.seek(0)
                MachineTypeDocument.objects.create(
                    machine_type=machine_type,
                    file=doc,
                    file_name=doc.name,
                    file_id=file_id,
                )

            CreateLog(
                request,
                "1",
                (f"Machine type '{name}' " f"created"),
            )

            return JsonResponse(
                {
                    "ok": True,
                    "message": ("Machine Type created."),
                    "id": str(machine_type.id),
                    "name": machine_type.name,
                }
            )

        except Exception as exc:

            AssetLogs.log(
                request,
                "2",
                (f"Machine type creation " f"failed: {exc}"),
            )

            return JsonResponse(
                {
                    "ok": False,
                    "message": str(exc),
                },
                status=500,
            )

    masters = MachineTypeMaster.objects.filter(
        **plant_filter,
        is_active=True,
    ).prefetch_related("documents")

    return render(
        request,
        "mbd_machine/add_type_master.html",
        {"masters": masters},
    )


@login_required(login_url="signin")
@require_POST
def machine_type_master_edit(request, type_id):
    """Edit machine type."""

    try:
        machine_type = MachineTypeMaster.objects.get(
            id=type_id,
            is_active=True,
        )
    except MachineTypeMaster.DoesNotExist:
        return JsonResponse(
            {
                "ok": False,
                "message": "Machine type not found.",
            },
            status=404,
        )

    name = request.POST.get("name", "").strip().upper()

    if not name:
        return JsonResponse(
            {
                "ok": False,
                "message": "Machine type name is required.",
            },
            status=400,
        )

    try:
        machine_type.name = name
        machine_type.save()

        # Handle deletions
        delete_doc_ids = request.POST.getlist("delete_doc_ids")
        for doc_id in delete_doc_ids:
            try:
                doc = MachineTypeDocument.objects.get(
                    id=doc_id, machine_type=machine_type
                )
                if machine_type.collection_id and doc.file_id:
                    _remove_file_from_rpt(
                        request, machine_type.collection_id, doc.file_id
                    )
                doc.delete()
            except MachineTypeDocument.DoesNotExist:
                pass

        # Handle new uploads
        new_documents = request.FILES.getlist("document")
        for doc in new_documents:
            file_id = _upload_file_to_rpt(request, doc)
            _wait_for_rpt_file_processed(file_id)
            _attach_file_to_collection(request, machine_type.collection_id, file_id)
            if hasattr(doc, "seek"):
                doc.seek(0)
            MachineTypeDocument.objects.create(
                machine_type=machine_type,
                file=doc,
                file_name=doc.name,
                file_id=file_id,
            )

        CreateLog(
            request,
            "1",
            (f"Machine type " f"'{machine_type.name}' updated"),
        )

        return JsonResponse(
            {
                "ok": True,
                "message": "Machine type updated successfully.",
                "name": machine_type.name,
            }
        )

    except Exception as exc:
        AssetLogs.log(
            request,
            "2",
            (f"Machine type update failed " f"| {exc}"),
        )

        return JsonResponse(
            {
                "ok": False,
                "message": str(exc),
            },
            status=500,
        )


@login_required(login_url="signin")
@require_POST
def machine_type_master_delete(request, type_id):
    """delete machine type master"""
    try:
        machine_type = MachineTypeMaster.objects.get(
            id=type_id,
            is_active=True,
        )

        machine_type.delete()

        return JsonResponse({"ok": True, "message": "Deleted successfully."})

    except Exception as exc:
        print("DELETE ERROR:", exc)
        raise
