$(document).ready(function () {
  $("#approvetable").DataTable();
});
$(document).on("submit", ".approve-form", function (e) {
  e.preventDefault();

  const form = this;

  Swal.fire({
    title: "Confirm Approval",
    text: "Are you sure you want to approve this calibration?",
    icon: "question",
    showCancelButton: true,
    confirmButtonColor: "#28a745",
    cancelButtonColor: "#d33",
    confirmButtonText: "Yes, Approve",
    cancelButtonText: "Cancel",
  }).then((result) => {
    if (result.isConfirmed) {
      form.submit();
    }
  });
});
