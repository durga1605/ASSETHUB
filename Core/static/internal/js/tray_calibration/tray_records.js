$(document).ready(function () {
  if (!$.fn.DataTable.isDataTable("#recordsTable")) {
    $("#recordsTable").DataTable({ pageLength: 25, order: [[1, "desc"]] });
  }

  /* ── Approval confirmation ── */
  $(document).on("submit", "form", function (e) {
    var form = this;
    // Check if the form is an approval form (contains the approve URL)
    if (
      $(form).attr("action") &&
      $(form).attr("action").includes("approve-record")
    ) {
      e.preventDefault();

      Swal.fire({
        title: "Confirm Approval?",
        text: "Are you sure you want to approve this calibration record?",
        icon: "question",
        showCancelButton: true,
        confirmButtonColor: "#28a745",
        cancelButtonColor: "#d33",
        confirmButtonText: "Yes, Approve",
        cancelButtonText: "Cancel",
      }).then(function (result) {
        if (result.isConfirmed) {
          form.submit();
        }
      });
    }
  });
});
