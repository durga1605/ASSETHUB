$(document).ready(function () {
  $("#assetsTable").DataTable();
});

document.addEventListener("DOMContentLoaded", function () {
  const installDateInput = document.getElementById("install_date");
  const initialMaintDateInput = document.getElementById("maint_date");
  const nextMaintDateInput = document.getElementById("maintenance_date");
  const form = document.getElementById("assetForm");

  // Flatpickr Initialization
  flatpickr("#install_date", {
    dateFormat: "Y-m-d",
    allowInput: true,
    onChange: function (selectedDates, dateStr) {
      initialMaintDateInput.min = dateStr;
      nextMaintDateInput.min = "";
    },
  });

  flatpickr("#maint_date", {
    dateFormat: "Y-m-d",
    allowInput: true,
    onChange: function (selectedDates, dateStr) {
      nextMaintDateInput.min = dateStr;
    },
  });

  flatpickr("#maintenance_date", {
    dateFormat: "Y-m-d",
    allowInput: true,
  });

  // Prevent Enter key submission
  form.addEventListener("keydown", function (event) {
    if (event.key === "Enter" && event.target.tagName !== "TEXTAREA") {
      event.preventDefault();
    }
  });

  // Delete Confirmation
  const deleteButtons = document.querySelectorAll(".delete-btn");
  deleteButtons.forEach(function (btn) {
    btn.addEventListener("click", function (e) {
      e.preventDefault();
      const url = btn.getAttribute("data-confirm-url");

      Swal.fire({
        title: "Are you sure?",
        text: "This asset will be permanently deleted.",
        icon: "warning",
        showCancelButton: true,
        confirmButtonColor: "#d33",
        cancelButtonColor: "#3085d6",
        confirmButtonText: "Yes, delete it!",
      }).then((result) => {
        if (result.isConfirmed) {
          window.location.href = url;
        }
      });
    });
  });

  document
    .querySelector('button[type="submit"]')
    .addEventListener("click", function (e) {
      e.preventDefault();

      if (!form.checkValidity()) {
        form.reportValidity();
        return;
      }

      const installStr = installDateInput.value;
      const maintStr = initialMaintDateInput.value;
      const nextStr = nextMaintDateInput.value;

      const install = installStr ? new Date(installStr) : null;
      const maint = maintStr ? new Date(maintStr) : null;
      const nextMaint = nextStr ? new Date(nextStr) : null;

      const minPower = parseFloat(document.getElementById("min_power").value);
      const maxPower = parseFloat(document.getElementById("max_power").value);

      if (maint && install && maint <= install) {
        Swal.fire({
          icon: "error",
          title: "Invalid Date",
          text: "Initial Maintenance Date must be after Installation Date.",
          confirmButtonColor: "#d33",
        });
        return;
      }

      if (nextMaint && maint && nextMaint <= maint) {
        Swal.fire({
          icon: "error",
          title: "Invalid Date",
          text: "Next Maintenance Date must be after Initial Maintenance Date.",
          confirmButtonColor: "#d33",
        });
        return;
      }

      if (!isNaN(minPower) && !isNaN(maxPower) && minPower >= maxPower) {
        Swal.fire({
          icon: "error",
          title: "Invalid Power Values",
          text: "Maximum Power must be greater than Minimum Power.",
          confirmButtonColor: "#d33",
        });
        return;
      }

      // All checks passed — show confirmation
      Swal.fire({
        title: "Are you sure?",
        text: "Do you want to submit this form?",
        icon: "question",
        showCancelButton: true,
        confirmButtonColor: "#3085d6",
        cancelButtonColor: "#d33",
        confirmButtonText: "Yes, submit it!",
        cancelButtonText: "Cancel",
      }).then((result) => {
        if (result.isConfirmed) {
          form.submit();
        }
      });
    });
});
