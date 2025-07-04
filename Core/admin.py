"""Admin configuration for the Asset Management application."""

from django.contrib import admin
from .models import (
    Asset,
    ServiceRequest,
    ServiceTask,
    AssetLogs,
    CalibrationTool,
    ToolCalibration,
    WeeklyPowerUsage,
    ChecklistSubmission,
    ChecklistItem,
    ChecklistTemplate,
)


class LogsAdmin(admin.ModelAdmin):
    """Admin for QmsLogs."""

    list_display = (
        "timestamp",
        "ip",
        "user",
        "get_user_first_name",
        "path",
        "level",
        "message",
    )
    list_filter = (
        "user",
        "ip",
        "path",
        "level",
    )
    search_fields = ("user__first_name", "user__username", "ip")
    date_hierarchy = "timestamp"

    def get_user_first_name(self, obj):
        """Get user's first name."""
        return obj.user.first_name if obj.user else "-"

    get_user_first_name.short_description = "Name"


# Register your models here.
admin.site.register(Asset)
admin.site.register(ServiceRequest)
admin.site.register(ServiceTask)
admin.site.register(AssetLogs, LogsAdmin)
admin.site.register(CalibrationTool)
admin.site.register(ToolCalibration)
admin.site.register(WeeklyPowerUsage)
admin.site.register(ChecklistSubmission)
admin.site.register(ChecklistItem)
admin.site.register(ChecklistTemplate)
