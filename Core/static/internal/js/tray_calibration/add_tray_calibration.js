document.addEventListener("DOMContentLoaded", function () {
  // Duplicate tray_no AJAX check
  const trayNoInput = document.querySelector("input[name='tray_no']");
  if (trayNoInput) {
    trayNoInput.addEventListener("change", function () {
      const trayNo = this.value.trim();
      if (!trayNo) return;

      fetch(CHECK_TRAY_NO_URL + "?tray_no=" + encodeURIComponent(trayNo))
        .then((res) => res.json())
        .then((data) => {
          if (data.exists) {
            Swal.fire({
              icon: "error",
              title: "Duplicate Tray No",
              text: "This Tray No already exists!",
            });
            this.value = "";
            this.focus();
          }
        });
    });
  }
  // Disable future dates
  const today = new Date().toISOString().split("T")[0];

  const purchaseDate = document.getElementById("purchase_date");
  const lastCleaningDate = document.getElementById("last_cleaning_date");

  if (purchaseDate) {
    purchaseDate.setAttribute("max", today);
  }

  if (lastCleaningDate) {
    lastCleaningDate.setAttribute("max", today);
  }
  function validateDate(input) {
    if (!input.value) return;

    const today = new Date().toISOString().split("T")[0];

    if (input.value > today) {
      Swal.fire({
        icon: "warning",
        title: "Invalid Date",
        text: "Future dates are not allowed.",
      });

      input.value = "";
      input.focus();
    }
  }

  purchaseDate?.addEventListener("change", function () {
    validateDate(this);
  });

  lastCleaningDate?.addEventListener("change", function () {
    validateDate(this);
  });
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
          text: "For DAYS, maximum allowed value is 365.",
          confirmButtonText: "OK",
        });
        freqInput.val(365);
      }

      if (unit === "months" && freq > 12) {
        Swal.fire({
          icon: "warning",
          title: "Invalid Frequency",
          text: "For MONTHS, maximum allowed value is 12.",
          confirmButtonText: "OK",
        });
        freqInput.val(12);
      }

      if (unit === "years" && freq > 1) {
        Swal.fire({
          icon: "warning",
          title: "Invalid Frequency",
          text: "For YEARS, maximum allowed value is 1.",
          confirmButtonText: "OK",
        });
        freqInput.val(1);
      }
    }

    freqInput.on("input", validateFrequency);
    unitSelect.on("change", validateFrequency);
  });

  // Submit confirmation
  const form = document.getElementById("trayForm");
  if (form) {
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      Swal.fire({
        title: "Are you sure?",
        text: "Do you want to add this Tray Calibration?",
        icon: "question",
        showCancelButton: true,
        confirmButtonText: "Yes, Submit",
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
    .querySelectorAll('#trayForm input[type="text"]')
    .forEach(function (el) {
      el.addEventListener("input", function () {
        this.value = this.value.toUpperCase();
      });
    });
});
