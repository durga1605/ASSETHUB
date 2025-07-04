"""URL configuration for the Core application."""

from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from . import views


urlpatterns = [
    path("dashboard", views.Index, name="index"),
    path("assets/", views.asset_list, name="asset_list"),
    path("assets/<uuid:asset_id>/", views.view_asset, name="view_asset"),
    path("assets/<uuid:asset_id>/edit/", views.edit_asset, name="edit_asset"),
    path("assets/<uuid:asset_id>/delete/", views.delete_asset, name="delete_asset"),
    path("service/chart/", views.service_status_chart, name="service_status_chart"),
    path("service/", views.service_request_list, name="service_request_list"),
    path("add_service_request/", views.add_service_request, name="addservicerequest"),
    path("service/view/<uuid:service_id>/", views.view_service, name="viewservice"),
    path("service/edit/<uuid:service_id>/", views.edit_service, name="editservice"),
    path(
        "service/update/<uuid:service_id>/", views.update_service, name="updateservice"
    ),
    path(
        "service/delete/<uuid:service_id>/", views.delete_service, name="deleteservice"
    ),
    path("get_machine_details/", views.get_machine_details, name="get_machine_details"),
    path(
        "service/clear/<uuid:service_id>/",
        views.clear_service_request,
        name="clear_service_request",
    ),
    path(
        "service/task/delete/<uuid:task_id>/",
        views.delete_service_task,
        name="delete_service_task",
    ),
    path("chart", views.chart, name="powerconsumptionchart"),
    path("checklist/summary/", views.checklist_summary_view, name="checklist_summary"),
    path(
        "checklist/view-all/<uuid:machine_id>/",
        views.view_all_checklists,
        name="view_all_checklists",
    ),
    path(
        "checklist/<uuid:checklist_id>/",
        views.checklist_detail,
        name="checklist_detail",
    ),
    path(
        "checklist/machine/<str:machine_id>/",
        views.machine_checklist_history,
        name="machine_checklist_history",
    ),
    path(
        "checklist_template/",
        views.checklist_template_admin,
        name="checklist_template_admin",
    ),
    path(
        "get_checklist_template/",
        views.get_checklist_template,
        name="get_checklist_template",
    ),
    path(
        "save_checklist_template/",
        views.save_checklist_template,
        name="save_checklist_template",
    ),
    path(
        "checklist/<uuid:checklist_id>/edit/",
        views.edit_checklist,
        name="edit_checklist",
    ),
    path("submit_checklist/", views.submit_checklist, name="submit_checklist"),
    path("checklist_operator", views.checklist_operator, name="checklist_operator"),
    path(
        "approve_checklist/<uuid:checklist_id>/",
        views.approve_checklist,
        name="approve_checklist",
    ),
    path(
        "delete_checklist/<uuid:checklist_id>/",
        views.delete_checklist,
        name="delete_checklist",
    ),
    path("tools/", views.tool_list, name="tool_list"),
    path("tools/add/", views.add_tool, name="add_tool"),
    path("get-tool-info/", views.get_tool_info, name="get_tool_info"),
    path("tools/<uuid:tool_id>/view/", views.view_tool, name="view_tool"),
    path("tools/<uuid:tool_id>/edit/", views.edit_tool, name="edit_tool"),
    path("tools/<uuid:tool_id>/delete/", views.delete_tool, name="delete_tool"),
    path(
        "tools/<uuid:tool_id>/calibrate/",
        views.add_calibration_detail,
        name="add_calibration",
    ),
    path(
        "get-frequency/",
        views.get_calibration_frequency,
        name="get_calibration_frequency",
    ),
    path(
        "calibrations/<uuid:cal_id>/delete/",
        views.delete_calibration,
        name="delete_calibration",
    ),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
