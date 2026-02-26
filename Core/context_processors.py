"""
Context processors for providing user-specific data to templates,
"""

from django.utils import timezone
from django.core.exceptions import ObjectDoesNotExist

from Accounts.models import Employee
from .models import PlantMenuPermission


def user_role(request):

    READ_ONLY_ROLES = ["1"]
    """Adds authenticated user's role, plant, and department to the template context."""

    if not request.user.is_authenticated:
        return {
            "user_role": None,
            "userPlant": None,
            "userDepartment": None,
        }

    try:
        user = Employee.objects.get(employee_code=request.user)
        user.last_seen = timezone.now()
        user.save()
        return {
            "user_role": user.role.role_id,
            "userPlant": user.plant.code if user.plant else None,
            "userDepartment": user.department.code if user.department else None,
        }
    except ObjectDoesNotExist:
        return {
            "user_role": None,
            "userPlant": None,
            "userDepartment": None,
        }


def plant_context(request):
    if request.user.is_authenticated:
        try:
            employee = Employee.objects.select_related("plant").get(
                employee_code=request.user
            )
            return {"plant_code": employee.plant.code if employee.plant else None}
        except Employee.DoesNotExist:
            pass
    return {"plant_code": None}


def allowed_menus(request):

    if request.user.is_authenticated:
        emp = Employee.objects.get(employee_code=request.user)

        menus = PlantMenuPermission.objects.filter(plant=emp.plant).values_list(
            "menu__code", flat=True
        )

    else:
        menus = []

    return {"allowed_menus": list(menus)}
