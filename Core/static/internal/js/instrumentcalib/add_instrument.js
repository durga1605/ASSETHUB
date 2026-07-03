document.addEventListener("DOMContentLoaded", function () {
  // Duplicate instrument check
  const instrumentInput = document.querySelector("input[name='instrument_id']");
  if (instrumentInput) {
    instrumentInput.addEventListener("change", function () {
      let instrumentID = this.value.trim();
      if (!instrumentID) return;

      fetch(CHECK_INSTRUMENT_URL + "?instrument_id=" + instrumentID)
        .then((res) => res.json())
        .then((data) => {
          if (data.exists) {
            Swal.fire({
              icon: "error",
              title: "Duplicate Instrument ID",
              text: "This Instrument ID already exists!",
            });
            this.value = "";
            this.focus();
          }
        });
    });
  }

  // // Flatpickr - Purchase Date
  // flatpickr("#purchase_date", {
  //   dateFormat: "Y-m-d",
  //   allowInput: true,
  // });

  // // Flatpickr - Calibration Date
  // flatpickr("#calibration_date", {
  //   dateFormat: "Y-m-d",
  //   allowInput: true,
  // });
  $(document).ready(function () {
    const freqInput = $('input[name="frequency"]');
    const unitSelect = $("#calibration_unit");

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
  const form = document.getElementById("assetForm");
  if (form) {
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      Swal.fire({
        title: "Are you sure?",
        text: "Do you want to add this Instrument?",
        icon: "question",
        showCancelButton: true,
        confirmButtonText: "Yes, Submit",
        cancelButtonText: "Cancel",
      }).then((result) => {
        if (result.isConfirmed) {
          // Submit form using AJAX to show success message
          const formData = new FormData(form);
          fetch(form.action || window.location.href, {
            method: "POST",
            body: formData,
            headers: {
              "X-Requested-With": "XMLHttpRequest",
            },
          })
            .then((response) => {
              if (response.ok) {
                Swal.fire({
                  icon: "success",
                  title: "Success!",
                  text: "Instrument added successfully!",
                  confirmButtonText: "OK",
                }).then(() => {
                  form.reset();
                  window.location.reload();
                });
              } else {
                throw new Error("Failed to add instrument");
              }
            })
            .catch((error) => {
              Swal.fire({
                icon: "error",
                title: "Error",
                text: "Failed to add instrument. Please try again.",
                confirmButtonText: "OK",
              });
              console.error("Error:", error);
            });
        }
      });
    });
  }
  $('#assetForm input[type="text"]').on("input", function () {
    this.value = this.value.toUpperCase();
  });
});
