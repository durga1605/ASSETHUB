$(document).ready(function () {
  if ($.fn.DataTable.isDataTable("#toolsetTable")) {
    $("#toolsetTable").DataTable().clear().destroy();
  }
  $("#toolsetTable").DataTable();
});
