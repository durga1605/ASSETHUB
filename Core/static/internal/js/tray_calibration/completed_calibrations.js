$(document).ready(function () {
  if (!$.fn.DataTable.isDataTable("#completed_tray_table")) {
    $("#completed_tray_table").DataTable({
      pageLength: 25,
      order: [[1, "desc"]],
    });
  }
});
