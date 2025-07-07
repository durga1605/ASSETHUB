$(document).ready(function () {
  if ($.fn.DataTable.isDataTable("#checklistTable")) {
    $("#checklistTable").DataTable().clear().destroy();
  }
  $("#checklistTable").DataTable();
});
