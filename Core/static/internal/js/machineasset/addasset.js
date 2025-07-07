$(document).ready(function () {
  $("#assetsTable").DataTable();
});

document.addEventListener("DOMContentLoaded", function () {
  flatpickr("#install_date", {
    dateFormat: "Y-m-d", // Matches HTML5 'date' input format
    allowInput: true,
  });

  flatpickr("#maint_date", {
    dateFormat: "Y-m-d", // Matches HTML5 'date' input format
    allowInput: true,
  });

  flatpickr("#maintenance_date", {
    dateFormat: "Y-m-d", // Matches HTML5 'date' input format
    allowInput: true,
  });

  const form = document.getElementById("assetForm");

  form.addEventListener("keydown", function (event) {
    if (event.key === "Enter" && event.target.tagName !== "TEXTAREA") {
      event.preventDefault(); // Prevent form submission on Enter
    }
  });
  const deleteButtons = document.querySelectorAll(".delete-btn");

  deleteButtons.forEach(function (btn) {
    btn.addEventListener("click", function (e) {
      e.preventDefault(); // Stop immediate navigation
      const url = btn.getAttribute("data-confirm-url");

      if (confirm("Are you sure you want to delete this asset?")) {
        window.location.href = url; // Proceed with deletion
      }
    });
  });
});

document.addEventListener("DOMContentLoaded", function () {
  const form = document.getElementById("assetForm");

  form.addEventListener("submit", function (e) {
    const install = new Date(document.getElementById("install_date").value);
    const maint = new Date(document.getElementById("maint_date").value);
    const nextMaint = new Date(
      document.getElementById("maintenance_date").value
    );
    const minPower = parseFloat(document.getElementById("min_power").value);
    const maxPower = parseFloat(document.getElementById("max_power").value);

    if (maint <= install) {
      alert("Initial Maintenance Date must be after Installation Date.");
      e.preventDefault();
    } else if (nextMaint <= maint) {
      alert("Next Maintenance Date must be after Initial Maintenance Date.");
      e.preventDefault();
    } else if (minPower >= maxPower) {
      alert("Minimum Power must be less than Maximum Power.");
      e.preventDefault();
    }
  });
});
