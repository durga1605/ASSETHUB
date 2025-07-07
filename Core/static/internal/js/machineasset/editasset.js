flatpickr("#install_date", { dateFormat: "Y-m-d", allowInput: true });
flatpickr("#maint_date", { dateFormat: "Y-m-d", allowInput: true });
flatpickr("#maintenance_date", { dateFormat: "Y-m-d", allowInput: true });

document.addEventListener("DOMContentLoaded", function () {
  const form = document.getElementById("assetForm");

  form.addEventListener("submit", function (e) {
    const installDate = new Date(document.getElementById("install_date").value);
    const maintDate = new Date(document.getElementById("maint_date").value);
    const nextMaintDate = new Date(
      document.getElementById("maintenance_date").value
    );
    const minPower = parseFloat(document.getElementById("min_power").value);
    const maxPower = parseFloat(document.getElementById("max_power").value);

    if (maintDate <= installDate) {
      alert("Initial Maintenance Date must be after Installation Date.");
      e.preventDefault();
      return;
    }

    if (nextMaintDate <= maintDate) {
      alert("Next Maintenance Date must be after Initial Maintenance Date.");
      e.preventDefault();
      return;
    }

    if (minPower >= maxPower) {
      alert("Minimum Power must be less than Maximum Power.");
      e.preventDefault();
      return;
    }
  });

  // Prevent accidental form submission via Enter
  form.addEventListener("keydown", function (event) {
    if (event.key === "Enter" && event.target.tagName !== "TEXTAREA") {
      event.preventDefault();
    }
  });
});
