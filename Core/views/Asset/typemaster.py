"""Views for Machine Type Master CRUD."""

import uuid

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from Accounts.models import Employee, Plant
from Core.utils.createLog import CreateLog
from ...models.asset import MachineTypeMaster


def _get_plant_filter(employee, selected_plant):
    """Return plant filter dict based on role."""
    if employee.role.role_id == "2":
        return {"plant__code": selected_plant} if selected_plant else {}
    return {"plant": employee.plant}


@login_required(login_url="signin")
def machine_type_master_view(request):
    """List and create machine type masters."""
    employee = Employee.objects.get(employee_code=request.user)
    plant_filter = _get_plant_filter(employee, request.session.get("selected_plant"))

    if request.method == "POST":
        name = request.POST.get("name", "").strip().upper()
        if not name:
            return JsonResponse(
                {"ok": False, "message": "Name is required."}, status=400
            )

        if MachineTypeMaster.objects.filter(**plant_filter, name=name).exists():
            return JsonResponse(
                {"ok": False, "message": "Machine type already exists."}, status=400
            )

        assigned_plant = (
            employee.plant
            if employee.role.role_id != "2"
            else Plant.objects.filter(
                code=request.session.get("selected_plant")
            ).first()
        )
        obj = MachineTypeMaster.objects.create(plant=assigned_plant, name=name)
        CreateLog(request, "1", f"Machine type '{name}' created id={obj.id}")
        return JsonResponse(
            {
                "ok": True,
                "message": "Machine type created.",
                "id": str(obj.id),
                "name": obj.name,
            }
        )

    masters = MachineTypeMaster.objects.filter(**plant_filter, is_active=True)
    return render(request, "mbd_machine/add_type_master.html", {"masters": masters})


@login_required(login_url="signin")
@require_POST
def machine_type_master_edit(request, type_id: uuid.UUID):
    """Edit a machine type master name."""
    try:
        obj = MachineTypeMaster.objects.get(id=type_id)
    except MachineTypeMaster.DoesNotExist:
        return JsonResponse({"ok": False, "message": "Record not found."}, status=404)

    name = request.POST.get("name", "").strip().upper()
    if not name:
        return JsonResponse({"ok": False, "message": "Name is required."}, status=400)

    obj.name = name
    obj.save()
    CreateLog(request, "1", f"Machine type id={type_id} updated to '{name}'")
    return JsonResponse({"ok": True, "message": "Updated.", "name": obj.name})


@login_required(login_url="signin")
@require_POST
def machine_type_master_delete(request, type_id: uuid.UUID):
    """Soft-delete a machine type master."""
    try:
        obj = MachineTypeMaster.objects.get(id=type_id)
    except MachineTypeMaster.DoesNotExist:
        return JsonResponse({"ok": False, "message": "Record not found."}, status=404)

    obj.is_active = False
    obj.save()
    CreateLog(request, "1", f"Machine type id={type_id} deleted")
    return JsonResponse({"ok": True, "message": "Deleted."})
