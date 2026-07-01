"""Shared helpers for the tray calibration view package."""

from django.http import JsonResponse

from Accounts.models import Division, Employee, Plant
from Core.utils.createLog import CreateLog

READ_ONLY_ROLES = ["1"]
ALLOWED_ROLES = ["1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5a", "5b", "6"]


# ─── Plant / Division resolution ─────────────────────────────────────────────


def get_plant_division_filter(request):
    """
    Return (employee, plant_filter, plant_code, selected_division).

    plant_code is None when a plant-selector role hasn't chosen a plant yet;
    callers should redirect to select_plant in that case.
    """
    employee = Employee.objects.get(employee_code=request.user)
    user_role = employee.role.role_id
    selected_plant = request.session.get("selected_plant")

    if user_role in ["2", "4b"]:
        if not selected_plant:
            return None, None, None, None
        plant_filter = {"plant__code": selected_plant}
        plant_code = selected_plant
    else:
        plant_filter = {"plant": employee.plant}
        plant_code = employee.plant.code

    if plant_code == "123":
        selected_division = (
            request.session.get("selected_division")
            if user_role == "2"
            else employee.division.code
        )
    else:
        selected_division = None

    return employee, plant_filter, plant_code, selected_division


def apply_division_filter(base_filter, plant_code, selected_division):
    """Return a copy of base_filter with an optional division constraint."""
    result = base_filter.copy()
    if plant_code == "123" and selected_division:
        result["division__code"] = selected_division
    return result


def get_plant_division_objects(plant_code, selected_division):
    """Return (Plant instance, Division instance or None)."""
    plant = Plant.objects.get(code=plant_code)
    division = None
    if plant_code == "123" and selected_division:
        division = Division.objects.get(code=selected_division)
    return plant, division


# ─── Response helpers ─────────────────────────────────────────────────────────


def json_error(msg, status=400):
    """Return a JSON error response."""
    return JsonResponse({"detail": msg}, status=status)


# ─── Logging helpers ─────────────────────────────────────────────────────────


def log_info(request, msg):
    """Write an INFO-level application log."""
    try:
        CreateLog(request, "INFO", msg)
    except Exception as exc:  # pylint: disable=broad-except
        try:
            CreateLog(request, "ERROR", f"Log write failed: {exc}")
        except Exception:  # pylint: disable=broad-except
            pass


def log_error(request, msg):
    """Write an ERROR-level application log."""
    try:
        CreateLog(request, "ERROR", msg)
    except Exception as exc:  # pylint: disable=broad-except
        try:
            CreateLog(request, "ERROR", f"Log write failed: {exc}")
        except Exception:  # pylint: disable=broad-except
            pass
