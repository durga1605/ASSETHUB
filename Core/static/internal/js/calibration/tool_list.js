$(document).ready(function () {
  $("#toolTable").DataTable();
});

// Delete confirmation for tool delete buttons
document.addEventListener("DOMContentLoaded", function () {
  const tooltipTriggerList = [].slice.call(
    document.querySelectorAll("[title]")
  );
  tooltipTriggerList.forEach(function (tooltipTriggerEl) {
    new bootstrap.Tooltip(tooltipTriggerEl);
  });

  document.querySelector("#toolTable").addEventListener("click", function (e) {
    if (e.target.closest(".btn-delete-tool")) {
      const confirmDelete = confirm(
        "Are you sure you want to delete this tool?"
      );
      if (!confirmDelete) {
        e.preventDefault(); // cancel the navigation
      }
    }
  });
});
