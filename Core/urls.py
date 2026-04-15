"""URL configuration for the Core application."""

from django.conf import settings
from django.conf.urls.static import static
from django.urls import path

from Core.views.API.api import (
    GetCollectionIdByMachine,
    MachineUploadedFilesAPI,
)

from .views import (
    assets,
    base,
    chart,
    checklist,
    metallurgy,
    service,
    tools,
    create_user,
    instcalib,
    powerconsumption,
    fmea,
    machine_details,
    mbd_machine,
    plant_selection,
    plantwise_menu,
    test,
    plant_email,
)

from .views.Instrument import (
    gauge,
    location,
    records,
    username,
    instrument_master,
    instrument,
)


API_URLPATTERNS = [
    path(
        "api/get_collection_id/",
        GetCollectionIdByMachine.as_view(),
        name="get_collection_id",
    ),
    path(
        "api/machine/files/",
        MachineUploadedFilesAPI.as_view(),
        name="machine-uploaded-files",
    ),
    # path(
    #     "api/get-collection-id-by-machine-master/",
    #     GetCollectionIdByMachineMaster.as_view(),
    #     name="get_collection_id_by_machine_master",
    # ),
]

urlpatterns = [
    *API_URLPATTERNS,
    path("home", base.Home, name="home"),
    path("dashboard", base.Index, name="index"),
    path("about-assethub/", base.about_assethub, name="about_assethub"),
    path("assets/", assets.asset_list, name="asset_list"),
    path("assets/<uuid:asset_id>/", assets.view_asset, name="view_asset"),
    path("assets/<uuid:asset_id>/edit/", assets.edit_asset, name="edit_asset"),
    path("assets/<uuid:asset_id>/delete/", assets.delete_asset, name="delete_asset"),
    path("asset/<uuid:asset_id>/files/", assets.asset_files, name="asset_files"),
    path("asset/file/<uuid:file_id>/delete/", assets.delete_asset_file),
    path("asset/qr/<uuid:asset_id>/", assets.asset_qr_view, name="asset_qr_view"),
    path("service/chart/", service.service_status_chart, name="service_status_chart"),
    path("service/", service.service_request_list, name="service_request_list"),
    path("add_service_request/", service.add_service_request, name="addservicerequest"),
    path("service/view/<uuid:service_id>/", service.view_service, name="viewservice"),
    path("service/edit/<uuid:service_id>/", service.edit_service, name="editservice"),
    path(
        "service/update/<uuid:service_id>/",
        service.update_service,
        name="updateservice",
    ),
    path(
        "service/delete/<uuid:service_id>/",
        service.delete_service,
        name="deleteservice",
    ),
    path(
        "get_machine_details/",
        checklist.get_machine_details,
        name="get_machine_details",
    ),
    path(
        "service/clear/<uuid:service_id>/",
        service.clear_service_request,
        name="clear_service_request",
    ),
    path(
        "service/task/delete/<uuid:task_id>/",
        service.delete_service_task,
        name="delete_service_task",
    ),
    path("chart", chart.chart, name="powerconsumptionchart"),
    path(
        "checklist/summary/", checklist.checklist_summary_view, name="checklist_summary"
    ),
    path(
        "checklist/view-all/<uuid:machine_id>/",
        checklist.view_all_checklists,
        name="view_all_checklists",
    ),
    path(
        "checklist/<uuid:checklist_id>/",
        checklist.checklist_detail,
        name="checklist_detail",
    ),
    path(
        "checklist/machine/<str:machine_id>/",
        checklist.machine_checklist_history,
        name="machine_checklist_history",
    ),
    path(
        "checklist_template/",
        checklist.checklist_template_admin,
        name="checklist_template_admin",
    ),
    path("get-machine-types/", checklist.get_machine_types, name="get_machine_types"),
    path(
        "get_checklist_template/",
        checklist.get_checklist_template,
        name="get_checklist_template",
    ),
    path(
        "save_checklist_template/",
        checklist.save_checklist_template,
        name="save_checklist_template",
    ),
    path(
        "checklist/<uuid:checklist_id>/edit/",
        checklist.edit_checklist,
        name="edit_checklist",
    ),
    path("submit_checklist/", checklist.submit_checklist, name="submit_checklist"),
    path("checklist_operator", checklist.checklist_operator, name="checklist_operator"),
    path(
        "approve_checklist/<uuid:checklist_id>/",
        checklist.approve_checklist,
        name="approve_checklist",
    ),
    path(
        "delete_checklist/<uuid:checklist_id>/",
        checklist.delete_checklist,
        name="delete_checklist",
    ),
    path("metallurgy/create/", metallurgy.create_ticket, name="create_ticket"),
    path("metallurgy/", metallurgy.metallurgy_dashboard, name="metallurgy_dashboard"),
    path(
        "metallurgy/fill/<str:report_register_no>/",
        metallurgy.fill_metallurgy_form,
        name="fill_metallurgy_form",
    ),
    path(
        "metallurgy/view/<str:report_register_no>/",
        metallurgy.view_ticket,
        name="view_ticket",
    ),
    path("metallurgy/qr/<str:report_no>/", metallurgy.qr_view, name="qr_view"),
    path(
        "metallurgy/save-sheet/",
        metallurgy.save_metallurgy_sheet,
        name="save_metallurgy_sheet",
    ),
    path("metallurgy/qr-list/", metallurgy.qr_reference_list, name="qr_reference_list"),
    path(
        "metallurgy/qr-page/<str:reference_no>/",
        metallurgy.generate_qr_page,
        name="generate_qr_page",
    ),
    path(
        "metallurgy/edit/<str:reference_no>/",
        metallurgy.edit_ticket,
        name="edit_ticket",
    ),
    path(
        "metallurgy/report/<str:report_register_no>/",
        metallurgy.view_metallurgy_report,
        name="view_metallurgy_report",
    ),
    path(
        "inspector/dashboard/",
        metallurgy.inspector_dashboard,
        name="inspector_dashboard",
    ),
    path(
        "report/<str:report_register_no>/export-excel/",
        metallurgy.export_metallurgy_excel,
        name="export_metallurgy_excel",
    ),
    path(
        "metallurgy/verify/<str:report_register_no>/",
        metallurgy.verify_ticket,
        name="verify_ticket",
    ),
    path(
        "metallurgy/approve/<str:report_register_no>/",
        metallurgy.approve_ticket,
        name="approve_ticket",
    ),
    path(
        "solve-ticket/",
        metallurgy.solve_metallurgy_ticket,
        name="solve_metallurgy_ticket",
    ),
    path(
        "metallurgy/all-tickets/",
        metallurgy.metallurgy_all_tickets,
        name="metallurgy_all_tickets",
    ),
    path("tools/create/", tools.tool_create, name="tool_create"),
    path("tools/lists/", tools.list_tool, name="list_tools"),
    path("toolset/create/", tools.create_toolset, name="create_toolset"),
    path("toolsets/", tools.toolset_list_view, name="toolset-list"),
    path("createuser/", create_user.createUser, name="createuser"),
    path("assignrole/", create_user.change_employee_role, name="assignrole"),
    path("power_dashboard/", powerconsumption.power_dashboard, name="power_dashboard"),
    path("live-chart-data/", powerconsumption.live_chart_data, name="live_chart_data"),
    path(
        "api/power-consumption/",
        powerconsumption.power_consumption_api,
        name="power_consumption_api",
    ),
    path(
        "machine/<str:machine_id>/",
        powerconsumption.machine_power_detail,
        name="machine_power_detail",
    ),
    path("machines/", powerconsumption.machine_overview, name="machine_overview"),
    path(
        "download-report/",
        powerconsumption.download_power_report,
        name="download_power_report",
    ),
    path("instruments/", records.instrument_list, name="instrument_list"),
    path("instruments/add/", instrument.add_instrument, name="add_instrument"),
    path(
        "instrument/<uuid:inst_id>/edit/",
        instrument.edit_instrument,
        name="edit_instrument",
    ),
    # path(
    #     "instruments/upcoming/",
    #     instcalib.upcoming_calibration,
    #     name="upcoming_calibration",
    # ),
    path(
        "instrument/<uuid:inst_id>/calibrate/",
        instcalib.calibrate_instrument,
        name="calibrate_instrument",
    ),
    path(
        "instrument/<uuid:inst_id>/history/",
        instcalib.instrument_history,
        name="instrument_history",
    ),
    path("rejections/", records.rejection_list, name="rejection_list"),
    path(
        "check-instrument-id/",
        instrument.check_instrument_id,
        name="check_instrument_id",
    ),
    path(
        "instrument/calibration/dashboard/",
        instcalib.calibration_dashboard,
        name="calibration_dashboard",
    ),
    path("calibrated-parts/", records.calibrated_parts, name="calibrated_parts"),
    path(
        "calibrated-parts/approve/<uuid:record_id>/",
        instcalib.approve_calibration,
        name="approve_calibration",
    ),
    path("sto-list/", records.sto_list, name="sto_list"),
    path(
        "instrument/service/",
        records.service_instrument_list,
        name="service_instrument_list",
    ),
    path(
        "calibration/history/<uuid:instrument_id>/",
        instcalib.instrument_calibration_history,
        name="instrument_calibration_history",
    ),
    path("masters/location/add/", location.add_location, name="add_location"),
    path("location/edit/<uuid:pk>/", location.edit_location, name="edit_location"),
    path(
        "location/delete/<uuid:pk>/", location.delete_location, name="delete_location"
    ),
    path(
        "gauge/check-duplicate/",
        gauge.check_gauge_duplicate,
        name="check_gauge_duplicate",
    ),
    path("masters/gauge/add/", gauge.add_gauge, name="add_gauge"),
    path("gauge/edit/<uuid:pk>/", gauge.edit_gauge, name="edit_gauge"),
    path("gauge/delete/<uuid:pk>/", gauge.delete_gauge, name="delete_gauge"),
    path("add-username/", username.add_username, name="add_username"),
    path("username/edit/<uuid:pk>/", username.edit_username, name="edit_username"),
    path(
        "username/delete/<uuid:pk>/", username.delete_username, name="delete_username"
    ),
    path(
        "instrument-master/",
        instrument_master.instrument_master,
        name="instrument_master",
    ),
    path(
        "instrument-master/edit/<int:pk>/",
        instrument_master.edit_instrument_master,
        name="edit_instrument_master",
    ),
    path(
        "instrument-master/delete/<int:pk>/",
        instrument_master.delete_instrument_master,
        name="delete_instrument_master",
    ),
    path(
        "calibration/master-report/",
        instcalib.calibration_master_report,
        name="calibration_master_report",
    ),
    path(
        "instrument-request/", instcalib.instrument_request, name="instrument_request"
    ),
    path("issue-instrument/", instcalib.issue_instrument, name="issue_instrument"),
    path("process-issue/", instcalib.process_issue, name="process_issue"),
    path("get-instruments/", instcalib.get_instruments, name="get_instruments"),
    path(
        "issue-detail/<uuid:request_id>/", instcalib.issue_detail, name="issue_detail"
    ),
    path(
        "receive-instrument/<uuid:request_id>/",
        instcalib.receive_instrument,
        name="receive_instrument",
    ),
    path(
        "instrument-history/<uuid:instrument_id>/",
        instcalib.instrument_history,
        name="instrument_history",
    ),
    path(
        "return-instrument/<uuid:request_id>/",
        instcalib.return_instrument,
        name="return_instrument",
    ),
    path(
        "instrument-tracking/",
        instcalib.instrument_tracking,
        name="instrument_tracking",
    ),
    path(
        "instrument-tracking-history/<uuid:instrument_id>/",
        instcalib.instrument_tracking_history,
        name="instrument_tracking_history",
    ),
    path("fmeadashboard/", fmea.dashboard, name="fmea_dashboard"),
    path("addpart/", fmea.add_part, name="fmea_add_part"),
    path("editpart/<uuid:part_id>/", fmea.edit_part, name="fmea_edit_part"),
    path("deletepart/<uuid:part_id>/", fmea.delete_part, name="fmea_delete_part"),
    path("history/<uuid:part_id>/", fmea.part_history, name="fmea_history"),
    path("fmea/parts/", fmea.part_list, name="fmea_part_list"),
    path("completed_records/", fmea.completed_reviews, name="fmea_completed"),
    path("pending_records/", fmea.pending_reviews, name="fmea_pending"),
    path("fmea/upcoming-dues/", fmea.upcoming_dues, name="fmea_upcoming_dues"),
    path("fmea/add-review-due/", fmea.add_review_for_due_parts, name="add_review_due"),
    path(
        "fmea/review-action/<uuid:pk>/",
        fmea.fmea_review_action,
        name="fmea_review_action",
    ),
    path(
        "operator-machine/upload/",
        machine_details.operator_machine_upload,
        name="operator_machine_upload",
    ),
    path(
        "operator-machine/",
        machine_details.operator_machine_list,
        name="operator_machine_list",
    ),
    path(
        "submission/<uuid:submission_id>/files/",
        machine_details.submission_files,
        name="submission_files",
    ),
    path("create/", mbd_machine.create_machine_master, name="create_machine_master"),
    path("qr/<uuid:pk>/", mbd_machine.machine_qr_view, name="machine_qr_view"),
    path(
        "machine/view/<uuid:pk>/", mbd_machine.machine_web_view, name="machine_web_view"
    ),
    path("list/", mbd_machine.machine_master_list, name="machine_master_list"),
    path(
        "operator/machine-pdf/",
        mbd_machine.machine_pdf_operator_view,
        name="machine_pdf_operator",
    ),
    path("machine/edit/<uuid:id>/", mbd_machine.machine_edit, name="machine_edit"),
    path(
        "machine/delete/<uuid:id>/", mbd_machine.machine_delete, name="machine_delete"
    ),
    path(
        "machine-field-master/",
        mbd_machine.machine_field_master_view,
        name="machine_field_master",
    ),
    path("machine-field-master/edit/<int:id>/", mbd_machine.machine_field_edit),
    path("machine-field-master/delete/<int:id>/", mbd_machine.machine_field_delete),
    path(
        "check-machine-id/",
        mbd_machine.check_machine_unique_id,
        name="check_machine_unique_id",
    ),
    path("select-plant/", plant_selection.select_plant, name="select_plant"),
    path(
        "plant-menu-config/", plantwise_menu.plant_menu_config, name="plant_menu_config"
    ),
    path("test/", test.test, name="test"),
    path("test-equipment/", test.test_equipment, name="test_equipment"),
    path(
        "test-equipment-details/",
        test.get_equipment_details,
        name="test_equipment_details",
    ),
    path(
        "plant-mail-config/",
        plant_email.plant_mail_config_list,
        name="plant_mail_config_list",
    ),
    path(
        "plant-mail-config/edit/<str:plant_code>/<str:menu_code>/",
        plant_email.edit_plant_mail_config,
        name="edit_plant_mail_config",
    ),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
