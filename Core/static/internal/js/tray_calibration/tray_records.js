$(document).ready(function () {
  if (!$.fn.DataTable.isDataTable("#recordsTable")) {
    $("#recordsTable").DataTable({ pageLength: 25, order: [[1, "desc"]] });
  }

  document.querySelectorAll("[id^='approve-form-']").forEach(function (form) {
    form.addEventListener("submit", function (e) {
      e.preventDefault();

      Swal.fire({
        title: "Confirm Approval?",
        text: "Approve this calibration record?",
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
    });
  });
});
