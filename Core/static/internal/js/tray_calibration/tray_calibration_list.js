document.addEventListener("DOMContentLoaded", function () {
  // Init DataTable
  if ($.fn.DataTable) {
    $("#trayTable").DataTable({
      pageLength: 25,
      order: [[0, "asc"]],
    });
  }

  // Delete confirmation
  document.querySelectorAll(".btn-delete").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const id = this.dataset.id;
      const name = this.dataset.name;
      Swal.fire({
        title: "Delete Tray?",
        text: `Are you sure you want to delete "${name}"?`,
        icon: "warning",
        showCancelButton: true,
        confirmButtonColor: "#d33",
        confirmButtonText: "Yes, Delete",
        cancelButtonText: "Cancel",
      }).then((result) => {
        if (result.isConfirmed) {
          document.getElementById("delete-form-" + id).submit();
        }
      });
    });
  });
});
