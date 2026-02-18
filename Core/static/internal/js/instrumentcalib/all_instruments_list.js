document.addEventListener("DOMContentLoaded", function () {
  var table = $("#table_list").DataTable();

  function updateCount() {
    $("#recordCount").text(
      "Total Records : " + table.rows({ filter: "applied" }).count(),
    );
  }

  function parseDMY(d) {
    if (!d || d === "-") return null;
    var parts = d.split("/");
    return new Date(parts[2], parts[1] - 1, parts[0]);
  }

  function parseYMD(d) {
    if (!d) return null;
    var parts = d.split("-");
    return new Date(parts[0], parts[1] - 1, parts[2]);
  }

  $.fn.dataTable.ext.search.push(function (settings, data) {
    if (settings.nTable.id !== "table_list") return true;

    var start = parseYMD($("#start_date").val());
    var end = parseYMD($("#end_date").val());
    var instrument = $("#instrument_filter").val().toLowerCase();
    var location = $("#location_filter").val().toLowerCase();
    var status = $("#status_filter").val().toLowerCase();

    var rowDate = parseDMY(data[4]);
    var rowInstrument = data[1].toLowerCase();
    var rowLocation = data[3].toLowerCase();
    var rowStatus = data[7].toLowerCase();

    if (start && rowDate && rowDate < start) return false;
    if (end && rowDate && rowDate > end) return false;
    if (instrument && rowInstrument !== instrument) return false;
    if (location && rowLocation !== location) return false;
    if (status && !rowStatus.includes(status)) return false;

    return true;
  });

  $("#applyFilter").on("click", function () {
    table.draw();
    updateCount();
  });

  $("#clearFilter").on("click", function () {
    $("#start_date").val("");
    $("#end_date").val("");
    $("#instrument_filter").val("");
    $("#location_filter").val("");
    $("#status_filter").val("");
    table.draw();
    updateCount();
  });

  updateCount();
});
