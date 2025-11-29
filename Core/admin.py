"""Admin configuration for the Asset Management application."""

from django.contrib import admin

from .models import (
    Asset,
    AssetLogs,
    CalibrationTool,
    ChecklistItem,
    ChecklistSubmission,
    ChecklistTemplate,
    MetallurgyReport,
    MetallurgyTicket,
    ServiceRequest,
    ServiceTask,
    ServiceTaskImage,
    Tool,
    ToolSet,
    ToolCalibration,
    WeeklyPowerUsage,
    PowerConsumptionLiveData,
    Instrument,
    CalibrationRecord,
    FMEAPart,
    FMEAHistory,
)


class AssetAdmin(admin.ModelAdmin):
    list_display = (
        "machine_id",
        "machine_type",
        "install_date",
        "maint_date",
        "maintenance_date",
        "min_power",
        "max_power",
    )
    list_filter = ("machine_type", "install_date", "maint_date", "maintenance_date")


class ServiceRequestAdmin(admin.ModelAdmin):
    list_display = (
        "service_number",
        "machine_id",
        "machine_name",
        "requested_date",
        "priority",
        "status",
        "uploaded_at",
    )
    list_filter = ("priority", "status", "requested_date", "uploaded_at")


class ServiceTaskAdmin(admin.ModelAdmin):
    list_display = (
        "service_request",
        "start_date",
        "end_date",
        "status_before",
        "status_after",
        "total_hours",
    )
    list_filter = ("status_before", "status_after", "start_date", "end_date")


class ServiceTaskImageAdmin(admin.ModelAdmin):
    list_display = ("service_task", "uploaded_at")
    list_filter = ("uploaded_at",)


class AssetLogsAdmin(admin.ModelAdmin):
    list_display = ("timestamp", "ip", "user", "path", "level", "message")
    list_filter = ("user", "ip", "path", "level", "timestamp")


class CalibrationToolAdmin(admin.ModelAdmin):
    list_display = (
        "tool_name",
        "tool_id",
        "purchase_date",
        "calibration_frequency",
        "calibration_unit",
        "next_calibration_date",
        "actual_calibration_date",
    )
    list_filter = (
        "calibration_unit",
        "purchase_date",
        "next_calibration_date",
        "actual_calibration_date",
    )


class ToolCalibrationAdmin(admin.ModelAdmin):
    list_display = (
        "tool",
        "calibrated_by",
        "calibration_date",
        "next_calibration_date",
        "location",
    )
    list_filter = ("calibration_date", "next_calibration_date", "location")


class WeeklyPowerUsageAdmin(admin.ModelAdmin):
    list_display = ("asset", "week_start", "average_power")
    list_filter = ("week_start",)


class PowerConsumptionLiveDataAdmin(admin.ModelAdmin):
    list_display = ("asset", "power_kwh", "timestamp", "cost_per_unit")
    list_filter = ("asset", "power_kwh")


class ChecklistSubmissionAdmin(admin.ModelAdmin):
    list_display = (
        "operator_qr",
        "machine",
        "submitted_at",
        "approved_by",
        "approved_date",
    )
    list_filter = ("machine", "submitted_at", "approved_by", "approved_date")


class ChecklistItemAdmin(admin.ModelAdmin):
    list_display = ("submission", "label", "value", "is_na")
    list_filter = ("is_na", "label")


class ChecklistTemplateAdmin(admin.ModelAdmin):
    list_display = ("machine_type", "label")
    list_filter = ("machine_type",)


class MetallurgyTicketAdmin(admin.ModelAdmin):
    list_display = ("report_register_no", "date", "part_number", "process", "status")
    list_filter = ("status", "date", "shift", "process", "vendor_details")


class MetallurgyReportAdmin(admin.ModelAdmin):
    list_display = (
        "ticket",
        "surface_hardness",
        "core_hardness",
        "effective_case_depth",
        "disposition",
        "checked_by",
        "verified_by",
        "approved_by",
        "submitted_by",
        "submitted_at",
    )
    list_filter = (
        "disposition",
        "checked_by",
        "verified_by",
        "approved_by",
        "submitted_at",
    )


class ToolAdmin(admin.ModelAdmin):
    list_display = ("tool_no", "tool_name", "tool_life_count", "status")
    list_filter = ("status",)


class ToolSetAdmin(admin.ModelAdmin):
    list_display = ("part_name",)
    list_filter = ("child_tools",)


class InstrumentAdmin(admin.ModelAdmin):
    list_display = (
        "instrument_id",
        "name",
        "calibration_frequency",
        "calibration_unit",
    )
    list_filter = (
        "instrument_id",
        "name",
    )


class CalibrationRecordAdmin(admin.ModelAdmin):
    list_display = (
        "instrument",
        "master_details",
        "master_file",
        "certificate",
        "status",
        "date",
        "next_calibration_date",
    )
    list_filter = ("instrument", "master_details", "status", "date")


class FMEApartAdmin(admin.ModelAdmin):
    list_display = (
        "part_no",
        "part_description",
        "last_review_date",
        "frequency_number",
        "frequency_unit",
        "next_review_date",
        "updated_by",
    )
    list_filter = (
        "part_no",
        "part_description",
        "last_review_date",
        "frequency_number",
        "frequency_unit",
        "next_review_date",
        "comments",
        "updated_by",
        "updated_at",
    )


class FMEAHistoryAdmin(admin.ModelAdmin):
    list_display = ("part", "review_date", "reviewer", "created_at")
    list_filter = ("part", "review_date", "reviewer", "comments", "created_at")


# Register your models here.
admin.site.register(Asset, AssetAdmin)
admin.site.register(ServiceRequest, ServiceRequestAdmin)
admin.site.register(ServiceTask, ServiceTaskAdmin)
admin.site.register(ServiceTaskImage, ServiceTaskImageAdmin)
admin.site.register(AssetLogs, AssetLogsAdmin)
admin.site.register(CalibrationTool, CalibrationToolAdmin)
admin.site.register(ToolCalibration, ToolCalibrationAdmin)
admin.site.register(WeeklyPowerUsage, WeeklyPowerUsageAdmin)
admin.site.register(ChecklistSubmission, ChecklistSubmissionAdmin)
admin.site.register(ChecklistItem, ChecklistItemAdmin)
admin.site.register(ChecklistTemplate, ChecklistTemplateAdmin)
admin.site.register(MetallurgyTicket, MetallurgyTicketAdmin)
admin.site.register(MetallurgyReport, MetallurgyReportAdmin)
admin.site.register(Tool, ToolAdmin)
admin.site.register(ToolSet, ToolSetAdmin)
admin.site.register(Instrument, InstrumentAdmin)
admin.site.register(CalibrationRecord, CalibrationRecordAdmin)
admin.site.register(PowerConsumptionLiveData, PowerConsumptionLiveDataAdmin)
admin.site.register(FMEAPart, FMEApartAdmin)
admin.site.register(FMEAHistory, FMEAHistoryAdmin)
