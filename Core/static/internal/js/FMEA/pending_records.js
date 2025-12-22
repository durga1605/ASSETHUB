$(document).ready(function () {
  // YEAR NAVIGATION
  $("#prevYear").click(function () {
    let y = parseInt($("#yearFilter").val() || new Date().getFullYear());
    if (y > 2000) $("#yearFilter").val(y - 1);
  });

  $("#nextYear").click(function () {
    let y = parseInt($("#yearFilter").val() || new Date().getFullYear());
    $("#yearFilter").val(y + 1);
  });

  // INIT DATATABLE
  var table = $("#pendingrecords").DataTable({
    pageLength: 10,
    ordering: true,
  });

  // FILTER LOGIC
  $.fn.dataTable.ext.search.push(function (settings, data) {
    if (settings.nTable.id !== "pendingrecords") return true;

    let startVal = $("#startDate").val();
    let endVal = $("#endDate").val();
    let monthVal = $("#monthFilter").val();
    let yearVal = $("#yearFilter").val();

    // Next Review Date column
    let dateStr = data[3];
    let nextReview = new Date(dateStr);

    if (isNaN(nextReview)) return false;

    if (startVal) {
      let s = new Date(startVal);
      if (nextReview < s) return false;
    }

    if (endVal) {
      let e = new Date(endVal);
      if (nextReview > e) return false;
    }

    if (monthVal !== "") {
      if (nextReview.getMonth() !== parseInt(monthVal)) return false;
    }

    // YEAR FILTER
    if (yearVal !== "" && yearVal !== null) {
      if (nextReview.getFullYear() !== parseInt(yearVal)) return false;
    }

    return true;
  });

  // APPLY FILTER
  $("#filterBtn").click(function () {
    table.draw();
    $("#recordCount").text(
      "Total Records: " + table.rows({ search: "applied" }).count()
    );
  });

  // CLEAR FILTER
  $("#clearBtn").click(function () {
    $("#startDate").val("");
    $("#endDate").val("");
    $("#monthFilter").val("");
    $("#yearFilter").val("");
    table.draw();
    $("#recordCount").text("Total Records: " + table.rows().count());
  });

  // INITIAL COUNT
  $("#recordCount").text("Total Records: " + table.rows().count());
});
