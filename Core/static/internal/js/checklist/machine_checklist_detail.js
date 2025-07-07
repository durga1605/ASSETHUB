$(document).ready(function () {
  $("#historyTable").DataTable();

  // Confirmation for delete buttons
  $("#historyTable").on("click", ".btn-delete-checklist", function (e) {
    const confirmDelete = confirm("Delete this checklist?");
    if (!confirmDelete) {
      e.preventDefault(); // Stop navigation
    }
  });
});
