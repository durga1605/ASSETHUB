"""
Views for Machine Type Document Master.
"""

import uuid

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST

from Accounts.models import Employee
from Core.utils.createLog import CreateLog

from ...models.asset import MachineTypeDocument, MachineTypeMaster


def _get_plant_filter(employee, selected_plant):
    """Return plant filter dict based on role."""
    if employee.role.role_id == "2":
        return {"plant__code": selected_plant} if selected_plant else {}
    return {"plant": employee.plant}


@login_required(login_url="signin")
def machine_type_document_master_view(request):
    """List machine types and their documents."""
    employee = Employee.objects.get(employee_code=request.user)
    plant_filter = _get_plant_filter(employee, request.session.get("selected_plant"))

    machine_types = MachineTypeMaster.objects.filter(**plant_filter, is_active=True)
    return render(
        request,
        "machine_asset/machine_type_document_master.html",
        {"machine_types": machine_types},
    )


@login_required(login_url="signin")
@require_POST
def machine_type_document_upload(request):
    """Upload a document for a machine type."""
    employee = Employee.objects.get(employee_code=request.user)
    plant_filter = _get_plant_filter(employee, request.session.get("selected_plant"))

    try:
        machine_type_id = request.POST.get("machine_type_id")
        file = request.FILES.get("file")
        file_name = request.POST.get("file_name", "").strip()

        if not machine_type_id or not file:
            return JsonResponse({"ok": False, "message": "Missing data."}, status=400)

        machine_type = get_object_or_404(
            MachineTypeMaster, id=machine_type_id, **plant_filter
        )

        if not file_name:
            file_name = file.name

        doc = MachineTypeDocument.objects.create(
            machine_type=machine_type,
            file=file,
            file_name=file_name,
        )

        CreateLog(
            request, "1", f"Doc '{file_name}' uploaded for type {machine_type.name}"
        )
        return JsonResponse({"ok": True, "message": "Uploaded successfully."})
    except Exception as e:
        return JsonResponse(
            {"ok": False, "id": str(doc.id), "message": str(e)}, status=500
        )


@login_required(login_url="signin")
@require_POST
def machine_type_document_edit(request, doc_id: uuid.UUID):
    """Rename a document."""
    try:
        doc = MachineTypeDocument.objects.get(id=doc_id)
        new_name = request.POST.get("file_name", "").strip()

        if not new_name:
            return JsonResponse({"ok": False, "message": "Name required."}, status=400)

        old_name = doc.file_name
        doc.file_name = new_name
        doc.save()

        CreateLog(
            request, "1", f"Doc id={doc_id} renamed from '{old_name}' to '{new_name}'"
        )
        return JsonResponse({"ok": True, "message": "Renamed successfully."})
    except MachineTypeDocument.DoesNotExist:
        return JsonResponse({"ok": False, "message": "Not found."}, status=404)
    except Exception as e:
        return JsonResponse({"ok": False, "message": str(e)}, status=500)


@login_required(login_url="signin")
@require_POST
def machine_type_document_delete(request, doc_id: uuid.UUID):
    """Delete a document."""
    try:
        doc = MachineTypeDocument.objects.get(id=doc_id)
        old_name = doc.file_name
        doc.delete()

        CreateLog(request, "1", f"Doc id={doc_id} ('{old_name}') deleted")
        return JsonResponse({"ok": True, "message": "Deleted successfully."})
    except MachineTypeDocument.DoesNotExist:
        return JsonResponse({"ok": False, "message": "Not found."}, status=404)
    except Exception as e:
        return JsonResponse({"ok": False, "message": str(e)}, status=500)
