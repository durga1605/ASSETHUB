"""
Context processors for providing user-specific data to templates,
"""

from django.core.exceptions import ObjectDoesNotExist
from django.utils import timezone

from Accounts.models import Employee
from Core.models.extra import PlantMenuPermission


def user_role(request):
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
    """Adds the plant code of the authenticated user to the template context."""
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
    """Adds the list of allowed menu codes for the plant to the template context."""

    menus = []

    if request.user.is_authenticated:
        try:
            emp = Employee.objects.get(employee_code=request.user)

            menus = PlantMenuPermission.objects.filter(plant=emp.plant).values_list(
                "menu__code", flat=True
            )

        except Employee.DoesNotExist:
            pass

    return {"allowed_menus": list(menus)}
