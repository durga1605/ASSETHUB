"""URL configuration for the Core application."""

from django.conf import settings
from django.conf.urls.static import static
from django.urls import path

from Core.views import (
    base,
    checklist,
    create_user,
    fmea,
    machine_details,
    plant_email,
    plant_report_prefix,
    plant_selection,
    plantwise_menu,
    service,
)
from Core.views.API import api
from Core.views.Asset import asset_list, feedback, master, typemaster
from Core.views.Instrument import (
    calibration_supplier,
    gauge,
    history,
    inst_calibrate,
    inst_dashboard,
    instrument,
    instrument_master,
    issue_receive,
    location,
    manufacturer_details,
    records,
    service_provider,
    username,
    vendor,
)
from Core.views.metallurgy import (
    dashboard,
    instrument_make_master,
    masters,
    met_lists,
    rejected_reports,
    report,
    scale_master,
)
from Core.views.tray_calibration import (
    completed_calibrations,
    stock_wise_tray,
    sub_masters,
    tray_calibrate,
    tray_dashboard,
    tray_master,
)

API_URLPATTERNS = [
    path(
        "api/get_collection_id/",
        api.GetCollectionIdByMachine.as_view(),
        name="get_collection_id",
    ),
    path(
        "api/machine/files/",
        api.MachineUploadedFilesAPI.as_view(),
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
    path("service/chart/", service.service_status_chart, name="service_status_chart"),
    path("service/", service.service_request_list, name="service_request_list"),
    path("add_service_request/", service.add_service_request, name="addservicerequest"),
    path(
        "service/tool-master/save/",
        service.save_service_tool_master,
        name="save_service_tool_master",
    ),
    path(
        "service/tool-master/list/",
        service.list_service_tool_master,
        name="list_service_tool_master",
    ),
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
    path("metallurgy/create/", masters.create_ticket, name="create_ticket"),
    path(
        "metallurgy/verify/<str:report_register_no>/",
        report.verify_ticket,
        name="verify_ticket",
    ),
    path(
        "metallurgy/approve/<str:report_register_no>/",
        report.approve_ticket,
        name="approve_ticket",
    ),
    path("metallurgy/", dashboard.metallurgy_dashboard, name="metallurgy_dashboard"),
    path(
        "metallurgy/fill/<str:report_register_no>/",
        masters.fill_metallurgy_form,
        name="fill_metallurgy_form",
    ),
    path(
        "metallurgy/view/<str:report_register_no>/",
        masters.view_ticket,
        name="view_ticket",
    ),
    path("metallurgy/qr/<str:report_no>/", met_lists.qr_view, name="qr_view"),
    path("metallurgy/qr-list/", met_lists.qr_reference_list, name="qr_reference_list"),
    path(
        "metallurgy/qr-page/<str:reference_no>/",
        met_lists.generate_qr_page,
        name="generate_qr_page",
    ),
    path(
        "metallurgy/edit/<int:ticket_id>/",
        masters.edit_ticket,
        name="edit_ticket",
    ),
    path(
        "metallurgy/report/<str:report_register_no>/",
        report.view_metallurgy_report,
        name="view_metallurgy_report",
    ),
    path(
        "inspector/dashboard/",
        dashboard.inspector_dashboard,
        name="inspector_dashboard",
    ),
    path(
        "report/<str:report_register_no>/export-pdf/",
        report.export_metallurgy_pdf,
        name="export_metallurgy_pdf",
    ),
    path(
        "solve-ticket/",
        report.solve_metallurgy_ticket,
        name="solve_metallurgy_ticket",
    ),
    path(
        "metallurgy/rejected-reports/",
        rejected_reports.metallurgy_operator_rejected_reports,
        name="metallurgy_rejected_reports",
    ),
    path(
        "metallurgy/rejected-reports/export/<str:export_format>/",
        rejected_reports.export_metallurgy_rejected_reports,
        name="metallurgy_rejected_reports_export",
    ),
    path(
        "metallurgy/all-tickets/",
        met_lists.metallurgy_all_tickets,
        name="metallurgy_all_tickets",
    ),
    path(
        "metallurgy/delete-ticket/<int:ticket_id>/",
        met_lists.delete_metallurgy_ticket,
        name="delete_metallurgy_ticket",
    ),
    path(
        "scale-master/",
        scale_master.scale_master,
        name="scale_master",
    ),
    path(
        "scale-master/delete/<uuid:id>/",
        scale_master.delete_scale_master,
        name="delete_scale_master",
    ),
    path("part-master/", masters.part_master_page, name="part_master_page"),
    path(
        "part-master/delete/<uuid:spec_id>/",
        masters.delete_part_master,
        name="delete_part_master",
    ),
    path("process-master/", masters.process_master_page, name="process_master_page"),
    path(
        "process-master/delete/<uuid:process_id>/",
        masters.delete_process_master,
        name="delete_process_master",
    ),
    path(
        "metallurgy/trend/export-excel/",
        dashboard.export_metallurgy_trend_excel,
        name="metallurgy_trend_excel",
    ),
    path("vendor-master/", masters.vendor_master_page, name="vendor_master_page"),
    path(
        "vendor-master/delete/<uuid:vendor_id>/",
        masters.delete_vendor_master,
        name="delete_vendor_master",
    ),
    path("inhouse-master/", masters.inhouse_master_page, name="inhouse_master_page"),
    path(
        "inhouse-master/delete/<uuid:inhouse_id>/",
        masters.delete_inhouse_master,
        name="delete_inhouse_master",
    ),
    path(
        "metallurgy-user-master/",
        masters.user_master_page,
        name="metallurgy_user_master_page",
    ),
    path(
        "metallurgy-user-master/delete/<uuid:user_id>/",
        masters.delete_user_master,
        name="delete_metallurgy_user_master",
    ),
    path("createuser/", create_user.createUser, name="createuser"),
    path("assignrole/", create_user.change_employee_role, name="assignrole"),
    path("instruments/", records.instrument_list, name="instrument_list"),
    path("instruments/add/", instrument.add_instrument, name="add_instrument"),
    path(
        "instrument/<uuid:inst_id>/edit/",
        instrument.edit_instrument,
        name="edit_instrument",
    ),
    path(
        "delete_instrument/<uuid:inst_id>/",
        instrument.delete_instrument,
        name="delete_instrument",
    ),
    # path(
    #     "instruments/upcoming/",
    #     instcalib.upcoming_calibration,
    #     name="upcoming_calibration",
    # ),
    path(
        "instrument/<uuid:inst_id>/calibrate/",
        inst_calibrate.calibrate_instrument,
        name="calibrate_instrument",
    ),
    path(
        "instrument/<uuid:inst_id>/history/",
        history.instrument_history,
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
        inst_dashboard.calibration_dashboard,
        name="calibration_dashboard",
    ),
    path(
        "instrument/calibration/dashboard/data/",
        inst_dashboard.calibration_dashboard_data,
        name="calibration_dashboard_data",
    ),
    path("calibrated-parts/", records.calibrated_parts, name="calibrated_parts"),
    path(
        "calibrated-parts/approve/<uuid:record_id>/",
        inst_calibrate.approve_calibration,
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
        history.instrument_calibration_history,
        name="instrument_calibration_history",
    ),
    path("masters/location/add/", location.add_location, name="add_location"),
    path("location/edit/<uuid:pk>/", location.edit_location, name="edit_location"),
    path(
        "location/delete/<uuid:pk>/", location.delete_location, name="delete_location"
    ),
    path("vendor-details/", vendor.vendor_details_page, name="vendor_details_page"),
    path(
        "vendor/edit/<uuid:pk>/", vendor.edit_vendor_details, name="edit_vendor_details"
    ),
    path(
        "vendor/delete/<uuid:pk>/",
        vendor.delete_vendor_details,
        name="delete_vendor_details",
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
        "instrument-master-view/",
        instrument_make_master.instrument_master_view,
        name="metallurgy_instrument_master",
    ),
    path(
        "instrument-master-view/edit/<uuid:id>/",
        instrument_make_master.instrument_master_view,
        name="edit_metallurgy_instrument",
    ),
    path(
        "instrument-master-view/delete/<uuid:id>/",
        instrument_make_master.delete_instrument,
        name="delete_metallurgy_instrument",
    ),
    path(
        "calibration/master-report/",
        inst_calibrate.calibration_master_report,
        name="calibration_master_report",
    ),
    path(
        "instrument-request/",
        issue_receive.instrument_request,
        name="instrument_request",
    ),
    path(
        "manufacturer/",
        manufacturer_details.add_manufacturer,
        name="add_manufacturer",
    ),
    path(
        "manufacturer/edit/<uuid:manufacturer_id>/",
        manufacturer_details.edit_manufacturer,
        name="edit_manufacturer",
    ),
    path(
        "manufacturer/delete/<uuid:manufacturer_id>/",
        manufacturer_details.delete_manufacturer,
        name="delete_manufacturer",
    ),
    path(
        "calibration-supplier/",
        calibration_supplier.add_calibration_supplier,
        name="add_calibration_supplier",
    ),
    path(
        "calibration-supplier/edit/<uuid:calibration_supplier_id>/",
        calibration_supplier.edit_calibration_supplier,
        name="edit_calibration_supplier",
    ),
    path(
        "calibration-supplier/delete/<uuid:calibration_supplier_id>/",
        calibration_supplier.delete_calibration_supplier,
        name="delete_calibration_supplier",
    ),
    path(
        "service-provider/",
        service_provider.add_service_provider,
        name="add_service_provider",
    ),
    path(
        "service-provider/edit/<uuid:service_provider_id>/",
        service_provider.edit_service_provider,
        name="edit_service_provider",
    ),
    path(
        "service-provider/delete/<uuid:service_provider_id>/",
        service_provider.delete_service_provider,
        name="delete_service_provider",
    ),
    path("issue-instrument/", issue_receive.issue_instrument, name="issue_instrument"),
    path("process-issue/", issue_receive.process_issue, name="process_issue"),
    path("get-instruments/", issue_receive.get_instruments, name="get_instruments"),
    path(
        "issue-detail/<uuid:request_id>/",
        issue_receive.issue_detail,
        name="issue_detail",
    ),
    path(
        "receive-instrument/<uuid:request_id>/",
        issue_receive.receive_instrument,
        name="receive_instrument",
    ),
    path(
        "instrument-history/<uuid:inst_id>/",
        history.instrument_history,
        name="instrument_history",
    ),
    path(
        "return-instrument/<uuid:request_id>/",
        issue_receive.return_instrument,
        name="return_instrument",
    ),
    path(
        "instrument-tracking/",
        inst_dashboard.instrument_tracking,
        name="instrument_tracking",
    ),
    path(
        "instrument-tracking-history/<uuid:instrument_id>/",
        history.instrument_tracking_history,
        name="instrument_tracking_history",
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
    path("create/", master.create_machine_master, name="create_machine_master"),
    path("qr/<uuid:pk>/", asset_list.machine_qr_view, name="machine_qr_view"),
    path(
        "machine/view/<uuid:pk>/", asset_list.machine_web_view, name="machine_web_view"
    ),
    path("list/", asset_list.machine_master_list, name="machine_master_list"),
    path(
        "operator/machine-pdf/",
        asset_list.machine_pdf_operator_view,
        name="machine_pdf_operator",
    ),
    path("machine/edit/<uuid:machine_id>/", master.machine_edit, name="machine_edit"),
    path(
        "machine/delete/<uuid:machine_id>/",
        master.machine_delete,
        name="machine_delete",
    ),
    path(
        "machine-field-master/",
        master.machine_field_master_view,
        name="machine_field_master",
    ),
    path("machine-field-master/edit/<int:machine_id>/", master.machine_field_edit),
    path(
        "machine-field-master/delete/<int:machine_id>/",
        master.machine_field_delete,
    ),
    path(
        "check-machine-id/",
        asset_list.check_machine_unique_id,
        name="check_machine_unique_id",
    ),
    path(
        "machine-feedback-master/",
        feedback.machine_feedback_question_master,
        name="machine_feedback_question_master",
    ),
    path(
        "machine-feedback-master/edit/<int:question_id>/",
        feedback.machine_feedback_question_edit,
        name="machine_feedback_question_edit",
    ),
    path(
        "machine-feedback-master/delete/<int:question_id>/",
        feedback.machine_feedback_question_delete,
        name="machine_feedback_question_delete",
    ),
    path(
        "machine-feedback/questions/<uuid:machine_id>/",
        feedback.machine_feedback_questions_api,
        name="machine_feedback_questions",
    ),
    path(
        "machine-feedback/submit/<uuid:machine_id>/",
        feedback.machine_feedback_submit_api,
        name="machine_feedback_submit",
    ),
    path(
        "machine-feedback/history/",
        feedback.machine_feedback_history,
        name="machine_feedback_history",
    ),
    path(
        "machine-feedback/response/<uuid:response_id>/",
        feedback.machine_feedback_response_detail_api,
        name="machine_feedback_response_detail",
    ),
    path(
        "machine-type-master/",
        typemaster.machine_type_master_view,
        name="machine_type_master",
    ),
    path(
        "machine-type-master/edit/<uuid:type_id>/",
        typemaster.machine_type_master_edit,
        name="machine_type_master_edit",
    ),
    path(
        "machine-type-master/delete/<uuid:type_id>/",
        typemaster.machine_type_master_delete,
        name="machine_type_master_delete",
    ),
    path(
        "machine-type-document/view/<uuid:doc_id>/",
        typemaster.view_machine_type_document,
        name="view_machine_type_document",
    ),
    path(
        "machine-type-documents/view/<uuid:type_id>/",
        typemaster.machine_type_documents_view,
        name="machine_type_documents_view",
    ),
    path(
        "machine-type-documents/api/<uuid:type_id>/",
        typemaster.machine_type_documents_api,
        name="machine_type_documents_api",
    ),
    path("select-plant/", plant_selection.select_plant, name="select_plant"),
    path(
        "plant-menu-config/", plantwise_menu.plant_menu_config, name="plant_menu_config"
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
    path(
        "plant-mail-config/edit/<str:plant_code>/<str:menu_code>/<str:division_code>/",
        plant_email.edit_plant_mail_config,
        name="edit_plant_mail_config_by_division",
    ),
    path(
        "report-prefix-master/",
        plant_report_prefix.report_prefix_master,
        name="report_prefix_master",
    ),
    path(
        "report-prefix-master/delete/<int:id>/",
        plant_report_prefix.delete_report_prefix,
        name="delete_report_prefix",
    ),
    path(
        "tray-calibration/dashboard/",
        tray_dashboard.tray_dashboard,
        name="tray_dashboard",
    ),
    path(
        "tray-calibration/dashboard/data/",
        tray_dashboard.tray_dashboard_data,
        name="tray_dashboard_data",
    ),
    path(
        "tray-calibration/add/",
        tray_master.add_tray_calibration,
        name="add_tray_calibration",
    ),
    path(
        "tray-calibration/list/",
        tray_master.tray_calibration_list,
        name="tray_calibration_list",
    ),
    path(
        "tray-calibration/edit/<uuid:tray_id>/",
        tray_master.edit_tray_calibration,
        name="edit_tray_calibration",
    ),
    path(
        "tray-calibration/delete/<uuid:tray_id>/",
        tray_master.delete_tray_calibration,
        name="delete_tray_calibration",
    ),
    path(
        "tray-calibration/check-tray-no/",
        tray_master.check_tray_no,
        name="check_tray_no",
    ),
    # Tray Master Data page (nav-pills: Tray Type + Tray Location)
    path(
        "tray-calibration/masters/",
        sub_masters.tray_master_data,
        name="tray_master_data",
    ),
    # Tray Type AJAX API
    path(
        "tray-calibration/api/tray-type/list/",
        sub_masters.tray_type_list,
        name="tray_type_list",
    ),
    path(
        "tray-calibration/api/tray-type/create/",
        sub_masters.tray_type_create,
        name="tray_type_create",
    ),
    path(
        "tray-calibration/api/tray-type/update/",
        sub_masters.tray_type_update,
        name="tray_type_update",
    ),
    path(
        "tray-calibration/api/tray-type/delete/",
        sub_masters.tray_type_delete,
        name="tray_type_delete",
    ),
    # Tray Location AJAX API
    path(
        "tray-calibration/api/tray-location/list/",
        sub_masters.tray_location_list,
        name="tray_location_list",
    ),
    path(
        "tray-calibration/api/tray-location/create/",
        sub_masters.tray_location_create,
        name="tray_location_create",
    ),
    path(
        "tray-calibration/api/tray-location/update/",
        sub_masters.tray_location_update,
        name="tray_location_update",
    ),
    path(
        "tray-calibration/api/tray-location/delete/",
        sub_masters.tray_location_delete,
        name="tray_location_delete",
    ),
    # Tray Calibrate + History
    path(
        "tray-calibration/calibrate/<uuid:tray_id>/",
        tray_calibrate.calibrate_tray,
        name="calibrate_tray",
    ),
    path(
        "tray-calibration/history/<uuid:tray_id>/",
        tray_calibrate.tray_cleaning_history,
        name="tray_cleaning_history",
    ),
    path(
        "tray-calibration/records/<uuid:tray_id>/",
        tray_calibrate.tray_records_view,
        name="tray_records_view",
    ),
    path(
        "tray-calibration/approve-record/<uuid:record_id>/",
        tray_calibrate.approve_tray_calibration_record,
        name="approve_tray_calibration_record",
    ),
    path(
        "tray-calibration/completed/",
        completed_calibrations.completed_tray_calibrations,
        name="completed_tray_calibrations",
    ),
    path(
        "tray-calibration/pending-approvals/",
        tray_calibrate.pending_tray_approvals,
        name="pending_tray_approvals",
    ),
    path(
        "tray-calibration/approve/<uuid:record_id>/",
        tray_calibrate.approve_tray_calibration,
        name="approve_tray_calibration",
    ),
    # Tray Cleaned By AJAX API
    path(
        "tray-calibration/api/cleaned-by/list/",
        sub_masters.tray_cleaned_by_list,
        name="tray_cleaned_by_list",
    ),
    path(
        "tray-calibration/api/cleaned-by/create/",
        sub_masters.tray_cleaned_by_create,
        name="tray_cleaned_by_create",
    ),
    path(
        "tray-calibration/api/cleaned-by/update/",
        sub_masters.tray_cleaned_by_update,
        name="tray_cleaned_by_update",
    ),
    path(
        "tray-calibration/api/cleaned-by/delete/",
        sub_masters.tray_cleaned_by_delete,
        name="tray_cleaned_by_delete",
    ),
    # Tray Status AJAX API
    path(
        "tray-calibration/api/status/list/",
        sub_masters.tray_status_list,
        name="tray_status_list",
    ),
    path(
        "tray-calibration/api/status/create/",
        sub_masters.tray_status_create,
        name="tray_status_create",
    ),
    path(
        "tray-calibration/api/status/update/",
        sub_masters.tray_status_update,
        name="tray_status_update",
    ),
    path(
        "tray-calibration/api/status/delete/",
        sub_masters.tray_status_delete,
        name="tray_status_delete",
    ),
    path(
        "stock-wise-tray/list/",
        stock_wise_tray.stock_wise_tray_list,
        name="stock_wise_tray_list",
    ),
    path(
        "stock-wise-tray/add/",
        stock_wise_tray.add_stock_wise_tray,
        name="add_stock_wise_tray",
    ),
    path(
        "stock-wise-tray/opening-qty/",
        stock_wise_tray.stock_wise_opening_qty,
        name="stock_wise_opening_qty",
    ),
    path(
        "stock-location/master/",
        stock_wise_tray.stock_location_master,
        name="stock_location_master",
    ),
    path(
        "stock-location/api/list/",
        stock_wise_tray.stock_location_list,
        name="stock_location_list",
    ),
    path(
        "stock-location/api/create/",
        stock_wise_tray.stock_location_create,
        name="stock_location_create",
    ),
    path(
        "stock-location/api/update/",
        stock_wise_tray.stock_location_update,
        name="stock_location_update",
    ),
    path(
        "stock-location/api/delete/",
        stock_wise_tray.stock_location_delete,
        name="stock_location_delete",
    ),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
