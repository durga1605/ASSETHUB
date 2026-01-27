function parseDMY(dateStr) {
  if (!dateStr || dateStr === "-") return null;
  let p = dateStr.split("-");
  return new Date(p[2], p[1] - 1, p[0]);
}

$(document).ready(function () {
  var table = $("#instrumentTable").DataTable({
    ordering: true,
  });

  $.fn.dataTable.ext.search.push(function (settings, data) {
    // ================= DATE FILTER =================
    let startVal = $("#start_date").val();
    let endVal = $("#end_date").val();

    let start = startVal ? new Date(startVal) : null;
    let end = endVal ? new Date(endVal) : null;

    let nextDateText = data[4]; // ✅ Next Calibration Date
    let nextDate = parseDMY(nextDateText);

    if (start || end) {
      if (!nextDate) return false;
      if (start && nextDate < start) return false;
      if (end && nextDate > end) return false;
    }

    // ================= STATUS FILTER =================
    let selectedStatus = $("#status_filter").val().toUpperCase();
    let rowStatus = $("<div>").html(data[6]).text().toUpperCase(); // ✅ strip HTML

    if (selectedStatus) {
      if (rowStatus !== selectedStatus) {
        return false;
      }
    }

    return true;
  });

  $("#applyFilter").on("click", function () {
    table.draw();
    updateCount();
  });

  $("#clearFilter").on("click", function () {
    $("#start_date").val("");
    $("#end_date").val("");
    $("#status_filter").val("");
    table.draw();
    updateCount();
  });

  function updateCount() {
    let total = table.rows({ filter: "applied" }).count();
    $("#recordCount").text("Total Records : " + total);
  }

  updateCount();
});
