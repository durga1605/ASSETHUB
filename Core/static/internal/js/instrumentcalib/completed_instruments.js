document.addEventListener("DOMContentLoaded", function () {
  // Init DataTable ONCE
  var table = $("#completed_parts").DataTable();

  // Count
  function updateCount() {
    $("#recordCount").text(
      "Total Records : " + table.rows({ filter: "applied" }).count(),
    );
  }

  // Date helpers
  function parseDMY(d) {
    if (!d) return null;
    var parts = d.split("/");
    return new Date(parts[2], parts[1] - 1, parts[0]);
  }

  function parseYMD(d) {
    if (!d) return null;
    var parts = d.split("-");
    return new Date(parts[0], parts[1] - 1, parts[2]);
  }

  // Custom filter
  $.fn.dataTable.ext.search.push(function (settings, data) {
    if (settings.nTable.id !== "completed_parts") return true;

    var start = parseYMD($("#start_date").val());
    var end = parseYMD($("#end_date").val());
    var instrument = $("#instrument_filter").val().toLowerCase();
    var status = $("#status_filter").val().toLowerCase();

    var rowDate = parseDMY(data[2]); // Calibration Date
    var rowInstrument = data[1].toLowerCase();
    var rowStatus = data[4].toLowerCase();

    if (start && rowDate < start) return false;
    if (end && rowDate > end) return false;
    if (instrument && rowInstrument !== instrument) return false;
    if (status && rowStatus !== status) return false;

    return true;
  });

  // Apply
  $("#applyFilter").on("click", function () {
    table.draw();
    updateCount();
  });

  // Clear
  $("#clearFilter").on("click", function () {
    $("#start_date").val("");
    $("#end_date").val("");
    $("#instrument_filter").val("");
    $("#status_filter").val("");
    table.draw();
    updateCount();
  });

  // Initial count
  updateCount();
});
