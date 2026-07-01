document.addEventListener("DOMContentLoaded", function () {
  // Frequency validation
  $(document).ready(function () {
    const freqInput = $("#frequency");
    const unitSelect = $("#cleaning_unit");

    function validateFrequency() {
      const freq = Number(freqInput.val());
      const unit = unitSelect.val()?.toLowerCase().trim();

      if (!freq || freq <= 0) return;

      if (unit === "days" && freq > 365) {
        Swal.fire({
          icon: "warning",
          title: "Invalid Frequency",
          text: "For DAYS, max is 365.",
        });
        freqInput.val(365);
      }
      if (unit === "months" && freq > 12) {
        Swal.fire({
          icon: "warning",
          title: "Invalid Frequency",
          text: "For MONTHS, max is 12.",
        });
        freqInput.val(12);
      }
      if (unit === "years" && freq > 1) {
        Swal.fire({
          icon: "warning",
          title: "Invalid Frequency",
          text: "For YEARS, max is 1.",
        });
        freqInput.val(1);
      }
    }

    freqInput.on("input", validateFrequency);
    unitSelect.on("change", validateFrequency);
  });

  // Submit confirmation
  const form = document.getElementById("trayEditForm");
  if (form) {
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      Swal.fire({
        title: "Are you sure?",
        text: "Do you want to update this Tray Calibration?",
        icon: "question",
        showCancelButton: true,
        confirmButtonText: "Yes, Update",
        cancelButtonText: "Cancel",
      }).then((result) => {
        if (result.isConfirmed) {
          form.submit();
        }
      });
    });
  }

  // Auto uppercase text inputs
  document
    .querySelectorAll('#trayEditForm input[type="text"]')
    .forEach(function (el) {
      el.addEventListener("input", function () {
        this.value = this.value.toUpperCase();
      });
    });
});
