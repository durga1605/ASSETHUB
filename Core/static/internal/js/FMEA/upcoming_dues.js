$(document).ready(function () {
  $("#upcomingdues").DataTable();
});
document.addEventListener("DOMContentLoaded", function () {
  function parseDate(dateStr) {
    if (!dateStr) return null;

    dateStr = dateStr.trim();

    if (dateStr === "Today") {
      return new Date();
    }

    // Handle dd-mm-yyyy or yyyy-mm-dd automatically
    const parts = dateStr.split("-");
    if (parts.length === 3) {
      // If first part has 4 digits, it's yyyy-mm-dd
      if (parts[0].length === 4) {
        return new Date(parts[0], parts[1] - 1, parts[2]);
      }
      // else dd-mm-yyyy
      return new Date(parts[2], parts[1] - 1, parts[0]);
    }
    return new Date(dateStr);
  }

  var table = $("#upcomingdues").DataTable({
    pageLength: 10,
  });

  $("#recordCount").text("Total Records: " + table.rows().count());

  $.fn.dataTable.ext.search.push(function (settings, data, dataIndex) {
    if (settings.nTable.id !== "upcomingdues") return true;

    var start = $("#startDate").val();
    var end = $("#endDate").val();
    var monthFilter = $("#monthFilter").val();

    var nextReviewStr = data[3];
    var reviewDate = parseDate(nextReviewStr);
    if (!reviewDate) return false;

    // --- DATE RANGE ---
    if (start) {
      let s = new Date(start);
      s.setHours(0, 0, 0, 0);
      if (reviewDate < s) return false;
    }

    if (end) {
      let e = new Date(end);
      e.setHours(23, 59, 59, 999);
      if (reviewDate > e) return false;
    }

    // --- MONTH FILTER ---
    if (monthFilter !== "") {
      if (reviewDate.getMonth() != parseInt(monthFilter)) {
        return false;
      }
    }

    return true;
  });

  // FILTER BUTTON
  $("#filterBtn").on("click", function () {
    table.draw();
    $("#recordCount").text(
      "Total Records: " + table.rows({ search: "applied" }).count()
    );
  });

  // CLEAR BUTTON
  $("#clearBtn").on("click", function () {
    $("#startDate").val("");
    $("#endDate").val("");
    $("#monthFilter").val("");
    table.draw();
    $("#recordCount").text("Total Records: " + table.rows().count());
  });
});
