$(document).ready(function () {
  $("#partsTable").DataTable({
    pageLength: 10,
    lengthMenu: [10, 25, 50, 100],
    order: [[0, "asc"]],
    responsive: true,
    autoWidth: false,
  });
});
