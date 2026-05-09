"""Admin configuration for the Accounts application."""

from django.contrib import admin
from .models import Plant, Department, Employee, Role, SapPlant, Division


class EmployeeAdmin(admin.ModelAdmin):
    """
    Custom admin interface for the Employee model.
    Displays employee details and customizes the admin form.
    """

    list_display = (
        "employee_code",
        "employee_name",
        "role",
        "plant",
        "department",
        "division",
        "last_seen",
        "created_at",
        "updated_at",
    )
    search_fields = ("employee_name", "employee_code__username", "email", "mobile")
    list_filter = (
        "dob",
        "doj",
        "last_seen",
        "created_at",
        "updated_at",
        "plant",
    )
    date_hierarchy = "created_at"

    def get_form(self, request, obj=None, change=False, **kwargs):
        """Returns a ModelForm where all fields are set to not required"""
        form = super().get_form(request, obj, change=change, **kwargs)
        for field in form.base_fields.values():
            field.required = False
        return form


admin.site.register(Plant)
admin.site.register(Department)
admin.site.register(Employee, EmployeeAdmin)
admin.site.register(Role)
admin.site.register(SapPlant)
admin.site.register(Division)
