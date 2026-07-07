$(document).ready(function () {
  if (!$.fn.DataTable.isDataTable("#historyTable")) {
    $("#historyTable").DataTable({ pageLength: 25, order: [[1, "desc"]] });
  }
});
