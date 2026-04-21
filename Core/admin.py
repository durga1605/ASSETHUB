"""Admin configuration for the Asset Management application."""

from django.contrib import admin

from .models import (
    Asset,
    AssetLogs,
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
    WeeklyPowerUsage,
    PowerConsumptionLiveData,
    Instrument,
    CalibrationRecord,
    CalibrationMasterDetail,
    CalibrationMasterFile,
    FMEAPart,
    FMEAHistory,
    MachineFile,
    MachineMaster,
    MachineMasterDetail,
    MachineFieldMaster,
    AssetDetail,
    MachineDocument,
    GaugeMaster,
    LocationMaster,
    UserNameMaster,
    InstrumentMaster,
    PlantMenuPermission,
    MenuMaster,
    PlantMailConfig,
    MachineServiceHistory,
    InstrumentRequest,
    InstrumentIssue,
    Specpartmaster,
)


class AssetAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "machine_id",
        "machine_type",
        "install_date",
        "maint_date",
        "maintenance_date",
        "min_power",
        "max_power",
        "machine_model_no",
        "operator_id",
        "collection_id",
    )
    list_filter = (
        "id",
        "machine_type",
        "install_date",
        "maint_date",
        "maintenance_date",
        "machine_model_no",
        "operator_id",
    )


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
    list_display = (
        "report_register_no",
        "date",
        "part_number",
        "process",
        "plant",
        "status",
    )
    list_filter = (
        "status",
        "date",
        "shift",
        "process",
        "plant",
        "vendor_details",
    )


class MetallurgyReportAdmin(admin.ModelAdmin):
    list_display = (
        "plant",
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
        "plant",
        "submitted_at",
    )


class SpecpartmasterAdmin(admin.ModelAdmin):
    list_display = (
        "part_no",
        "part_name",
        "surface_min",
        "surface_max",
        "core_min",
        "core_max",
        "ecd_min",
        "ecd_max",
        "case_micro",
        "core_micro",
        "gbo",
        "carbide",
        "created_at",
        "plant",
    )
    list_filter = ("part_no", "part_name", "plant")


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
        "plant",
        "division",
        "issued_location",
        "calibration_frequency",
        "calibration_unit",
    )
    list_filter = (
        "instrument_id",
        "name",
        "plant",
        "division",
    )


class CalibrationRecordAdmin(admin.ModelAdmin):
    list_display = (
        "instrument",
        "certificate",
        "status",
        "reaction_plan",
        "date",
        "next_calibration_date",
        "created_at",
        "updated_at",
    )
    list_filter = ("instrument", "status", "date")


class FMEApartAdmin(admin.ModelAdmin):
    list_display = (
        "part_no",
        "part_description",
        "last_review_date",
        "frequency_number",
        "frequency_unit",
        "next_review_date",
        "completed_cycles",
        "updated_by",
        "plant",
    )
    list_filter = ("part_no", "part_description", "updated_by", "plant")


class FMEAHistoryAdmin(admin.ModelAdmin):
    list_display = ("part", "review_date", "reviewer", "created_at", "plant")
    list_filter = ("part", "review_date", "reviewer", "comments", "created_at", "plant")


class CalibrationMasterDetailAdmin(admin.ModelAdmin):
    list_display = ("detail",)
    list_filter = ("detail",)


class CalibrationMasterFileAdmin(admin.ModelAdmin):
    list_display = ("file",)
    list_filter = ("file",)


class MachineFileAdmin(admin.ModelAdmin):
    list_display = (
        "file",
        "uploaded_at",
        "file_id",
    )
    list_filter = ("file",)


class MachineMasterAdmin(admin.ModelAdmin):
    list_display = (
        "machine_name",
        "machine_unique_id",
        "created_at",
        "qr_code",
        "collection_id",
        "plant",
    )
    list_filter = ("machine_name", "plant")


class MachineDocumentAdmin(admin.ModelAdmin):
    list_display = ("master", "file_id", "plant")


class MachineMasterDetailAdmin(admin.ModelAdmin):
    list_display = (
        "key",
        "value",
        "plant",
        "master",
    )
    search_fields = ["master__machine_unique_id"]


class AssetDetailAdmin(admin.ModelAdmin):
    list_display = (
        "key",
        "value",
    )


class MachineFieldMasterAdmin(admin.ModelAdmin):
    list_display = ("name", "plant")


class GaugeMasterAdmin(admin.ModelAdmin):
    list_display = (
        "gauge_name",
        "plant",
        "division",
        "procedure_file",
        "created_at",
        "updated_at",
    )
    list_filter = ("plant", "division", "gauge_name")


class LocationMasterAdmin(admin.ModelAdmin):
    list_display = ("location_name", "created_at", "plant", "division", "updated_at")
    list_filter = ("plant", "division", "location_name")


class UserNameMasterAdmin(admin.ModelAdmin):
    list_display = ("username", "plant", "division", "created_at", "updated_at")
    list_filter = ("plant", "username")


class InstrumentMasterAdmin(admin.ModelAdmin):
    list_display = ("due_date", "plant", "certificate", "created_at", "updated_at")
    list_filter = ("plant",)


class InstrumentRequestAdmin(admin.ModelAdmin):
    list_display = (
        "request_date",
        "requested_by",
        "location",
        "machine_name",
        "instrument",
        "status",
        "plant",
        "division",
        "created_at",
        "updated_at",
    )
    list_filter = ("status", "instrument", "plant", "division", "request_date")


class InstrumentIssueAdmin(admin.ModelAdmin):
    list_display = (
        "instrument",
        "request",
        "plant",
        "division",
        "issued_by",
        "issue_date",
        "instrument_description",
        "return_date",
        "returned_by",
    )
    list_filter = ("plant", "division", "instrument", "return_date")


class MenumasterAdmin(admin.ModelAdmin):
    list_display = ("code", "name")


class PlantMenuPermissionAdmin(admin.ModelAdmin):
    list_display = ("menu", "plant")


class PlantMailConfigAdmin(admin.ModelAdmin):
    list_display = ("to_emails", "cc_emails", "bcc_emails", "plant", "menu")


class MachineServiceHistoryAdmin(admin.ModelAdmin):
    list_display = (
        "plant",
        "notification",
        "equipment",
        "equipment_description",
        "problem",
        "work_center",
        "start_date",
        "end_date",
        "start_time",
        "end_time",
        "downtime",
        "status",
        "created_at",
    )
    list_filter = ("plant", "start_date", "end_date")


# Register your models here.
admin.site.register(Asset, AssetAdmin)
admin.site.register(ServiceRequest, ServiceRequestAdmin)
admin.site.register(ServiceTask, ServiceTaskAdmin)
admin.site.register(ServiceTaskImage, ServiceTaskImageAdmin)
admin.site.register(AssetLogs, AssetLogsAdmin)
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
admin.site.register(CalibrationMasterDetail, CalibrationMasterDetailAdmin)
admin.site.register(CalibrationMasterFile, CalibrationMasterFileAdmin)
admin.site.register(MachineFile, MachineFileAdmin)
admin.site.register(MachineMaster, MachineMasterAdmin)
admin.site.register(MachineMasterDetail, MachineMasterDetailAdmin)
admin.site.register(MachineFieldMaster, MachineFieldMasterAdmin)
admin.site.register(AssetDetail, AssetDetailAdmin)
admin.site.register(MachineDocument, MachineDocumentAdmin)
admin.site.register(GaugeMaster, GaugeMasterAdmin)
admin.site.register(LocationMaster, LocationMasterAdmin)
admin.site.register(UserNameMaster, UserNameMasterAdmin)
admin.site.register(InstrumentMaster, InstrumentMasterAdmin)
admin.site.register(MenuMaster, MenumasterAdmin)
admin.site.register(PlantMenuPermission, PlantMenuPermissionAdmin)
admin.site.register(PlantMailConfig, PlantMailConfigAdmin)
admin.site.register(MachineServiceHistory, MachineServiceHistoryAdmin)
admin.site.register(InstrumentRequest, InstrumentRequestAdmin)
admin.site.register(InstrumentIssue, InstrumentIssueAdmin)
admin.site.register(Specpartmaster, SpecpartmasterAdmin)
