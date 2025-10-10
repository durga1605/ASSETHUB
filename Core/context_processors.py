"""
Context processors for providing user-specific data to templates,
"""

from django.utils import timezone
from django.core.exceptions import ObjectDoesNotExist

from Accounts.models import Employee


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
