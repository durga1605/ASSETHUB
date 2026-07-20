"""Admin configuration for the Asset Management application."""

from django.contrib import admin

from Core.models.asset import (Asset, AssetDetail, MachineDocument,
                               MachineFeedbackAnswer,
                               MachineFeedbackQuestionMaster,
                               MachineFeedbackResponse, MachineFieldMaster,
                               MachineFile, MachineMaster, MachineMasterDetail,
                               MachineServiceHistory, MachineTypeDocument,
                               MachineTypeMaster)
from Core.models.checklist import (ChecklistItem, ChecklistSubmission,
                                   ChecklistTemplate)
from Core.models.extra import (AssetLogs, MenuMaster, PlantMailConfig,
                               PlantMenuPermission)
from Core.models.fmea import FMEAHistory, FMEAPart
from Core.models.instruments import (CalibrationMasterDetail,
                                     CalibrationMasterFile,
                                     CalibrationMonthCount, CalibrationRecord,
                                     CalibrationSupplierDetails, GaugeMaster,
                                     Instrument, InstrumentCalibrationSOP,
                                     InstrumentIssue, InstrumentMaster,
                                     InstrumentPartGauge, InstrumentRequest,
                                     LocationMaster, ManufacturerDetails,
                                     ServiceProviderDetails, UserNameMaster)
from Core.models.metallurgy import (InhouseMaster, MetallurgyInstrument,
                                    MetallurgyReport, MetallurgyTicket,
                                    MetallurgyUserMaster, ProcessMaster,
                                    ScaleMaster, Specpartmaster, VendorMaster)
from Core.models.service_request import (ServiceRequest, ServiceTask,
                                         ServiceTaskImage,
                                         ServiceToolSpareMaster)
from Core.models.tray_calibration import (TrayCalibration, TrayCleanedByMaster,
                                          TrayCleaningRecord,
                                          TrayLocationMaster, TrayStatusMaster,
                                          TrayTypeMaster)


class AssetAdmin(admin.ModelAdmin):
    """Admin configuration for the Asset model."""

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
    """Admin configuration for ServiceRequest model."""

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
    """Admin configuration for ServiceTask model."""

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
    """Admin configuration for ServiceTaskImage model."""

    list_display = ("service_task", "uploaded_at")
    list_filter = ("uploaded_at",)


class ServiceToolSpareMasterAdmin(admin.ModelAdmin):
    """Admin configuration for ServiceToolSpareMaster model."""

    list_display = (
        "tool_name",
        "spare_details",
        "is_active",
        "created_at",
        "updated_at",
        "plant",
    )
    list_filter = ("tool_name", "is_active", "created_at", "updated_at", "plant")


class AssetLogsAdmin(admin.ModelAdmin):
    """Admin configuration for AssetLogs model."""

    list_display = ("timestamp", "ip", "user", "path", "level", "message")
    list_filter = ("user", "ip", "path", "level", "timestamp")


class ChecklistSubmissionAdmin(admin.ModelAdmin):
    """Admin configuration for ChecklistSubmission model."""

    list_display = (
        "operator_qr",
        "machine",
        "submitted_at",
        "approved_by",
        "approved_date",
    )
    list_filter = ("machine", "submitted_at", "approved_by", "approved_date")


class ChecklistItemAdmin(admin.ModelAdmin):
    """Admin configuration for ChecklistItem model."""

    list_display = ("submission", "label", "value", "is_na")
    list_filter = ("is_na", "label")


class ChecklistTemplateAdmin(admin.ModelAdmin):
    """Admin configuration for ChecklistTemplate model."""

    list_display = ("machine_type", "label")
    list_filter = ("machine_type",)


class MetallurgyTicketAdmin(admin.ModelAdmin):
    """Admin configuration for MetallurgyTicket model."""

    list_display = (
        "report_register_no",
        "date",
        "part_number",
        "process",
        "plant",
        "ticket_created_at",
        "division",
        "status",
    )
    list_filter = (
        "status",
        "date",
        "shift",
        "process",
        "plant",
        "division",
        "vendor_details",
    )

    def get_form(self, request, obj=None, change=False, **kwargs):
        """Return ModelForm with all fields not required."""
        form = super().get_form(request, obj, change=change, **kwargs)
        for field in form.base_fields.values():
            field.required = False
        return form


class MetallurgyReportAdmin(admin.ModelAdmin):
    """Admin configuration for MetallurgyReport model."""

    list_display = (
        "plant",
        "division",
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
        "division",
        "submitted_at",
    )

    def get_form(self, request, obj=None, change=False, **kwargs):
        """Return ModelForm with all fields not required."""
        form = super().get_form(request, obj, change=change, **kwargs)
        for field in form.base_fields.values():
            field.required = False
        return form


class SpecpartmasterAdmin(admin.ModelAdmin):
    """Admin configuration for Specpartmaster model."""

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
        "division",
    )
    list_filter = ("part_no", "part_name", "plant", "division")


class ProcessMasterAdmin(admin.ModelAdmin):
    """Admin configuration for ProcessMaster model."""

    list_display = ("process_name", "plant", "division", "created_at")
    list_filter = ("process_name", "plant", "division")


class VendorMasterAdmin(admin.ModelAdmin):
    """Admin configuration for VendorMaster model."""

    list_display = ("vendor_name", "plant", "division", "created_at")
    list_filter = ("vendor_name", "plant", "division")


class InhouseMasterAdmin(admin.ModelAdmin):
    """Admin configuration for InhouseMaster model."""

    list_display = ("inhouse_name", "plant", "division", "created_at")
    list_filter = ("inhouse_name", "plant", "division")


class MetallurgyUserMasterAdmin(admin.ModelAdmin):
    """Admin configuration for MetallurgyUserMaster model."""

    list_display = ("employee_name", "plant", "division", "created_at")
    list_filter = ("employee_name", "plant", "division")


class MetallurgyInstrumentAdmin(admin.ModelAdmin):
    """Admin configuration for MetallurgyInstrument model."""

    list_display = (
        "instrument_id",
        "description",
        "make_model",
        "created_at",
        "plant",
        "division",
    )
    list_filter = ("plant", "division")


class ScaleMasterAdmin(admin.ModelAdmin):
    """Admin configuration for ScaleMaster model."""

    list_display = ("scale_name", "scale_type", "plant", "division", "created_at")
    list_filter = ("scale_name", "scale_type", "plant", "division")


class InstrumentAdmin(admin.ModelAdmin):
    """Admin configuration for Instrument model."""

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
    list_search_fields = ("instrument_id", "name", "plant", "division")


class InstrumentCalibrationSOPAdmin(admin.ModelAdmin):
    """Admin configuration for InstrumentCalibrationSOP model."""

    list_display = ("instrument", "file", "created_at", "updated_at")
    list_filter = ("instrument",)


class InstrumentPartGaugeAdmin(admin.ModelAdmin):
    """Admin configuration for InstrumentPartGauge model."""

    list_display = ("instrument", "part_number", "gauge_name", "created_at")
    list_filter = ("instrument",)


class CalibrationRecordAdmin(admin.ModelAdmin):
    """Admin configuration for CalibrationRecord model."""

    list_display = (
        "plant",
        "instrument",
        "certificate",
        "status",
        "reaction_plan",
        "date",
        "next_calibration_date",
        "is_approved",
        "created_at",
        "updated_at",
    )
    list_filter = ("instrument", "status", "date", "plant")


class FMEApartAdmin(admin.ModelAdmin):
    """Admin configuration for FMEAPart model."""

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
    """Admin configuration for FMEAHistory model."""

    list_display = ("part", "review_date", "reviewer", "created_at", "plant")
    list_filter = ("part", "review_date", "reviewer", "comments", "created_at", "plant")


class CalibrationMasterDetailAdmin(admin.ModelAdmin):
    """Admin configuration for CalibrationMasterDetail model."""

    list_display = ("detail",)
    list_filter = ("detail",)


class CalibrationMasterFileAdmin(admin.ModelAdmin):
    """Admin configuration for CalibrationMasterFile model."""

    list_display = ("file",)
    list_filter = ("file",)


class MachineFileAdmin(admin.ModelAdmin):
    """Admin configuration for MachineFile model."""

    list_display = (
        "file",
        "uploaded_at",
        "file_id",
    )
    list_filter = ("file",)


class MachineMasterAdmin(admin.ModelAdmin):
    """Admin configuration for MachineMaster model."""

    list_display = (
        "machine_name",
        "machine_unique_id",
        "machine_type",
        "created_at",
        "qr_code",
        "collection_id",
        "plant",
    )
    list_filter = ("machine_name", "machine_type", "plant")


class MachineTypeMasterAdmin(admin.ModelAdmin):
    """Admin configuration for MachineTypeMaster model."""

    list_display = ("name", "plant", "collection_id", "created_at")
    list_filter = ("plant", "name")


class MachineTypeDocumentAdmin(admin.ModelAdmin):
    """Admin configuration for MachineTypeDocument model."""

    list_display = ("file_name", "file", "file_id", "uploaded_at")
    list_filter = ("file",)


class MachineDocumentAdmin(admin.ModelAdmin):
    """Admin configuration for MachineDocument model."""

    list_display = ("master", "file_id", "plant")


class MachineMasterDetailAdmin(admin.ModelAdmin):
    """Admin configuration for MachineMasterDetail model."""

    list_display = (
        "key",
        "value",
        "plant",
        "master",
    )
    search_fields = ["master__machine_unique_id"]


class AssetDetailAdmin(admin.ModelAdmin):
    """Admin configuration for AssetDetail model."""

    list_display = (
        "key",
        "value",
    )


class MachineFieldMasterAdmin(admin.ModelAdmin):
    """Admin configuration for MachineFieldMaster model."""

    list_display = ("name", "plant")


class MachineFeedbackQuestionMasterAdmin(admin.ModelAdmin):
    """Admin configuration for MachineFeedbackQuestionMaster model."""

    list_display = (
        "question_text",
        "question_type",
        "display_order",
        "is_active",
        "plant",
    )
    list_filter = ("question_type", "is_active", "plant")


class MachineFeedbackResponseAdmin(admin.ModelAdmin):
    """Admin configuration for MachineFeedbackResponse model."""

    list_display = ("id", "machine", "submitted_by", "submitted_at", "plant")
    list_filter = ("plant", "submitted_at")


class MachineFeedbackAnswerAdmin(admin.ModelAdmin):
    """Admin configuration for MachineFeedbackAnswer model."""

    list_display = ("response", "question")


class GaugeMasterAdmin(admin.ModelAdmin):
    """Admin configuration for GaugeMaster model."""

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
    """Admin configuration for LocationMaster model."""

    list_display = ("location_name", "created_at", "plant", "division", "updated_at")
    list_filter = ("plant", "division", "location_name")


class UserNameMasterAdmin(admin.ModelAdmin):
    """Admin configuration for UserNameMaster model."""

    list_display = ("username", "plant", "division", "created_at", "updated_at")
    list_filter = ("plant", "username")


class InstrumentMasterAdmin(admin.ModelAdmin):
    """Admin configuration for InstrumentMaster model."""

    list_display = ("due_date", "plant", "certificate", "created_at", "updated_at")
    list_filter = ("plant",)


class InstrumentRequestAdmin(admin.ModelAdmin):
    """Admin configuration for InstrumentRequest model."""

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
    """Admin configuration for InstrumentIssue model."""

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


class ManufacturerDetailsAdmin(admin.ModelAdmin):
    """Admin configuration for ManufacturerDetails model."""

    list_display = ("manufacturer_name", "plant", "division", "is_active", "created_at")
    list_filter = ("plant", "division", "is_active")


class ServiceProviderAdmin(admin.ModelAdmin):
    """Admin configuration for ServiceProviderDetails model."""

    list_display = (
        "service_provider_name",
        "plant",
        "division",
        "is_active",
        "created_at",
    )
    list_filter = ("plant", "division", "is_active")


class CalibrationsupplierAdmin(admin.ModelAdmin):
    """Admin configuration for CalibrationSupplierDetails model."""

    list_display = (
        "calibration_supplier_name",
        "plant",
        "division",
        "is_active",
        "created_at",
    )
    list_filter = ("plant", "division", "is_active")


class MenumasterAdmin(admin.ModelAdmin):
    """Admin configuration for MenuMaster model."""

    list_display = ("code", "name")


class PlantMenuPermissionAdmin(admin.ModelAdmin):
    """Admin configuration for PlantMenuPermission model."""

    list_display = ("menu", "plant")


class PlantMailConfigAdmin(admin.ModelAdmin):
    """Admin configuration for PlantMailConfig model."""

    list_display = ("to_emails", "cc_emails", "bcc_emails", "plant", "menu", "division")


class MachineServiceHistoryAdmin(admin.ModelAdmin):
    """Admin configuration for MachineServiceHistory model."""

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


class CalibrationMonthCountAdmin(admin.ModelAdmin):
    """Admin configuration for CalibrationMonthCount model."""

    list_display = ("month", "plant", "division", "scheduled_count")
    list_filter = ("month", "plant", "division")


class TrayTypeMasterAdmin(admin.ModelAdmin):
    """Admin configuration for TrayTypeMaster model."""

    list_display = ("tray_type", "plant", "division", "is_active", "created_at")
    list_filter = ("plant", "division", "is_active")


class TrayLocationMasterAdmin(admin.ModelAdmin):
    """Admin configuration for TrayLocationMaster model."""

    list_display = ("location_name", "plant", "division", "is_active", "created_at")
    list_filter = ("plant", "division", "is_active")
    search_fields = ("location_name",)


class TrayCleanedByMasterAdmin(admin.ModelAdmin):
    """Admin configuration for TrayCleanedByMaster model."""

    list_display = ("name", "plant", "division", "is_active", "created_at")
    list_filter = ("plant", "division", "is_active")
    search_fields = ("name",)


class TrayStatusMasterAdmin(admin.ModelAdmin):
    """Admin configuration for TrayStatusMaster model."""

    list_display = ("status_name", "plant", "division", "is_active", "created_at")
    list_filter = ("plant", "division", "is_active")


class TrayCalibrationAdmin(admin.ModelAdmin):
    """Admin configuration for TrayCalibration model."""

    list_display = (
        "tray_no",
        "tray_type",
        "tray_part_no",
        "plant",
        "division",
        "purchase_date",
        "last_cleaning_date",
        "tray_calibration_frequency",
        "tray_calibration_unit",
        "next_cleaning_date",
        "tray_issued_location",
        "tray_weight_kg",
    )
    list_filter = ("plant", "division", "tray_type", "tray_calibration_unit")
    search_fields = ("tray_no", "tray_part_no")


class TrayCleaningRecordAdmin(admin.ModelAdmin):
    """Admin configuration for TrayCleaningRecord model."""

    list_display = (
        "tray",
        "calibration_date",
        "cleaned_by",
        "issued_location",
        "status",
        "is_approved",
        "plant",
        "division",
        "created_at",
    )
    list_filter = ("plant", "division", "status", "is_approved", "calibration_date")
    search_fields = ("tray__tray_no",)


# Register your models here.
admin.site.register(Asset, AssetAdmin)
admin.site.register(ServiceRequest, ServiceRequestAdmin)
admin.site.register(ServiceTask, ServiceTaskAdmin)
admin.site.register(ServiceTaskImage, ServiceTaskImageAdmin)
admin.site.register(AssetLogs, AssetLogsAdmin)
admin.site.register(ChecklistSubmission, ChecklistSubmissionAdmin)
admin.site.register(ChecklistItem, ChecklistItemAdmin)
admin.site.register(ChecklistTemplate, ChecklistTemplateAdmin)
admin.site.register(MetallurgyTicket, MetallurgyTicketAdmin)
admin.site.register(MetallurgyReport, MetallurgyReportAdmin)
admin.site.register(Instrument, InstrumentAdmin)
admin.site.register(InstrumentCalibrationSOP, InstrumentCalibrationSOPAdmin)
admin.site.register(InstrumentPartGauge, InstrumentPartGaugeAdmin)
admin.site.register(CalibrationRecord, CalibrationRecordAdmin)
admin.site.register(FMEAPart, FMEApartAdmin)
admin.site.register(FMEAHistory, FMEAHistoryAdmin)
admin.site.register(CalibrationMasterDetail, CalibrationMasterDetailAdmin)
admin.site.register(CalibrationMasterFile, CalibrationMasterFileAdmin)
admin.site.register(MachineFile, MachineFileAdmin)
admin.site.register(MachineMaster, MachineMasterAdmin)
admin.site.register(MachineMasterDetail, MachineMasterDetailAdmin)
admin.site.register(MachineFieldMaster, MachineFieldMasterAdmin)
admin.site.register(MachineFeedbackQuestionMaster, MachineFeedbackQuestionMasterAdmin)
admin.site.register(MachineFeedbackResponse, MachineFeedbackResponseAdmin)
admin.site.register(MachineFeedbackAnswer, MachineFeedbackAnswerAdmin)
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
admin.site.register(CalibrationMonthCount, CalibrationMonthCountAdmin)
admin.site.register(ProcessMaster, ProcessMasterAdmin)
admin.site.register(VendorMaster, VendorMasterAdmin)
admin.site.register(InhouseMaster, InhouseMasterAdmin)
admin.site.register(MetallurgyUserMaster, MetallurgyUserMasterAdmin)
admin.site.register(ServiceToolSpareMaster, ServiceToolSpareMasterAdmin)
admin.site.register(MachineTypeMaster, MachineTypeMasterAdmin)
admin.site.register(MachineTypeDocument, MachineTypeDocumentAdmin)
admin.site.register(ScaleMaster, ScaleMasterAdmin)
admin.site.register(MetallurgyInstrument, MetallurgyInstrumentAdmin)
admin.site.register(TrayTypeMaster, TrayTypeMasterAdmin)
admin.site.register(TrayLocationMaster, TrayLocationMasterAdmin)
admin.site.register(TrayCleanedByMaster, TrayCleanedByMasterAdmin)
admin.site.register(TrayStatusMaster, TrayStatusMasterAdmin)
admin.site.register(TrayCalibration, TrayCalibrationAdmin)
admin.site.register(TrayCleaningRecord, TrayCleaningRecordAdmin)
admin.site.register(ManufacturerDetails, ManufacturerDetailsAdmin)
admin.site.register(CalibrationSupplierDetails, CalibrationsupplierAdmin)
admin.site.register(ServiceProviderDetails, ServiceProviderAdmin)
