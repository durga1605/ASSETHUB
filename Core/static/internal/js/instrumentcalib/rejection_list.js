// Table date: dd/mm/yyyy
function parseDMY(dateStr) {
  if (!dateStr) return null;
  let p = dateStr.split("/");
  if (p.length !== 3) return null;
  return new Date(p[2], p[1] - 1, p[0]);
}

// Input date: yyyy-mm-dd
function parseYMD(dateStr) {
  if (!dateStr) return null;
  let p = dateStr.split("-");
  if (p.length !== 3) return null;
  return new Date(p[0], p[1] - 1, p[2]);
}

$(document).ready(function () {
  var table = $("#rejectedtable").DataTable({
    ordering: true,
  });

  function updateCount() {
    $("#recordCount").text(
      "Total Records : " + table.rows({ filter: "applied" }).count(),
    );
  }

  // 🔴 CUSTOM DATATABLE FILTER
  $.fn.dataTable.ext.search.push(function (settings, data) {
    var start = parseYMD($("#start_date").val());
    var end = parseYMD($("#end_date").val());

    var rowDate = parseDMY(data[3]); // Date column (4th column)

    if (!rowDate) return false;

    if (start && rowDate < start) return false;
    if (end && rowDate > end) return false;

    return true;
  });

  // Apply filter
  $("#applyFilter").on("click", function () {
    table.draw();
    updateCount();
  });

  // Clear filter
  $("#clearFilter").on("click", function () {
    $("#start_date").val("");
    $("#end_date").val("");
    table.draw();
    updateCount();
  });

  // Initial count
  updateCount();
});
