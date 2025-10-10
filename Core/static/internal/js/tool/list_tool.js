$(document).ready(function () {
  // Initialize DataTable
  $("#toolTable").DataTable({
    pageLength: 10,
    lengthMenu: [5, 10, 25, 50],
    ordering: true,
    searching: true,
    columnDefs: [{ orderable: true, targets: [0, 1, 2, 3] }],
  });

  // Enable Bootstrap tooltips
  const tooltipTriggerList = [].slice.call(
    document.querySelectorAll("[title]")
  );
  tooltipTriggerList.forEach(function (tooltipTriggerEl) {
    new bootstrap.Tooltip(tooltipTriggerEl);
  });

  // Delete confirmation handler
  document.querySelector("#toolTable").addEventListener("click", function (e) {
    if (e.target.closest(".btn-delete-tool")) {
      const confirmDelete = confirm(
        "Are you sure you want to delete this tool?"
      );
      if (!confirmDelete) {
        e.preventDefault(); // Cancel the navigation
      }
    }
  });
});
