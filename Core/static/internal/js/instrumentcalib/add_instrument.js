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
          form.submit();
        }
      });
    });
  }
});

$(document).ready(function () {
  $('#assetForm input[type="text"]').on("input", function () {
    this.value = this.value.toUpperCase();
  });
});

$(document).ready(function () {
  const freqInput = $('input[name="frequency"]');
  const unitSelect = $("#calibration_unit");

  function validateFrequency() {
    const freq = parseInt(freqInput.val(), 10);
    const unit = unitSelect.val();

    if (!freq || freq <= 0) return;

    if ((unit === "months" || unit === "years") && freq > 1) {
      Swal.fire({
        icon: "warning",
        title: "Invalid Frequency",
        text: `For ${unit.toUpperCase()}, maximum allowed value is 1.`,
        confirmButtonText: "OK",
      });

      freqInput.val(1); // auto-correct
    }
  }

  freqInput.on("input", validateFrequency);
  unitSelect.on("change", validateFrequency);
});
