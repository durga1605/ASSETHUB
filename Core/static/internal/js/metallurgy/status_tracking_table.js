$(document).ready(function () {
  const ticketTable = document.getElementById("ticketTable");
  if (!ticketTable) return;

  const hasActions = ticketTable.dataset.hasActions === "true";
  const options = hasActions
    ? { columnDefs: [{ targets: -1, orderable: false, searchable: false }] }
    : {};

  if (!$.fn.DataTable.isDataTable(ticketTable)) {
    $(ticketTable).DataTable(options);
  }
});
