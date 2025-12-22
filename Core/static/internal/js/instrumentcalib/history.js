$(document).ready(function () {
  $("#historyTable").DataTable({
    pageLength: 10,
    order: [[0, "desc"]], // sort by Date descending
  });
});
