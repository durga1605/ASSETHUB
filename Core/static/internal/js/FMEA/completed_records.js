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
  var table = $("#completedrecords").DataTable({
    pageLength: 10,
    ordering: true,
  });

  // FILTER LOGIC
  $.fn.dataTable.ext.search.push(function (settings, data) {
    if (settings.nTable.id !== "completedrecords") return true;

    let startVal = $("#startDate").val();
    let endVal = $("#endDate").val();
    let monthVal = $("#monthFilter").val();
    let yearVal = $("#yearFilter").val();

    let reviewDateStr = data[3]; // column 3
    let review = new Date(reviewDateStr);

    if (isNaN(review)) return false;

    if (startVal) {
      let s = new Date(startVal);
      if (review < s) return false;
    }

    if (endVal) {
      let e = new Date(endVal);
      if (review > e) return false;
    }

    if (monthVal !== "") {
      if (review.getMonth() !== parseInt(monthVal)) return false;
    }

    // YEAR FILTER
    if (yearVal !== "" && yearVal !== null) {
      if (review.getFullYear() !== parseInt(yearVal)) return false;
    }

    return true;
  });

  // FILTER BUTTON
  $("#filterBtn").click(function () {
    table.draw();
    $("#recordCount").text(
      "Total Records: " + table.rows({ search: "applied" }).count(),
    );
  });

  // CLEAR BUTTON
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

document.addEventListener("click", function (e) {
  const btn = e.target.closest(".review-action-btn");
  if (!btn) return;

  const historyId = btn.dataset.id;
  const action = btn.dataset.action;
  const isApprove = action === "approve";

  Swal.fire({
    title: isApprove ? "Approve Review?" : "Reject Review?",
    text: isApprove
      ? "This review will be marked as completed."
      : "This review will be rejected.",
    icon: "warning",
    showCancelButton: true,
    confirmButtonColor: isApprove ? "#198754" : "#dc3545",
    cancelButtonColor: "#6c757d",
    confirmButtonText: "Yes, Confirm",
    cancelButtonText: "Cancel",
  }).then((result) => {
    if (result.isConfirmed) {
      const form = document.getElementById("reviewActionForm");
      form.action = `/core/fmea/review-action/${historyId}/`;
      document.getElementById("reviewActionInput").value = action;
      form.submit();
    }
  });
});
