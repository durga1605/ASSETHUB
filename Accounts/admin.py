"""Admin configuration for the Accounts application."""

from django.contrib import admin
from .models import Plant, Department, Employee, Role


admin.site.register(Plant)
admin.site.register(Department)
admin.site.register(Employee)
admin.site.register(Role)
