const MAX_SOP_FILE_SIZE = 7 * 1024 * 1024;

function refreshSopFilePreview() {
  const preview = document.getElementById("sopFilePreview");
  if (!preview) return;

  preview.innerHTML = "";
  document.querySelectorAll(".sop-file-input").forEach((input, index) => {
    const file = input.files && input.files[0];
    if (!file) return;

    const item = document.createElement("li");
    item.className = "sop-file-preview-item";
    item.textContent = `${index + 1}. ${file.name} (${(file.size / 1024 / 1024).toFixed(2)} MB)`;
    preview.appendChild(item);
  });
}

function validateSopFiles() {
  const inputs = document.querySelectorAll(".sop-file-input");
  for (const input of inputs) {
    const file = input.files && input.files[0];
    if (file && file.size > MAX_SOP_FILE_SIZE) {
      Swal.fire({
        icon: "error",
        title: "File Too Large",
        text: `"${file.name}" exceeds 7 MB. Please choose a smaller file.`,
      });
      return false;
    }
  }
  return true;
}

document.addEventListener("DOMContentLoaded", function () {
  const sopFileWrapper = document.getElementById("sopFileWrapper");
  const childGaugeWrapper = document.getElementById("childGaugeWrapper");

  if (sopFileWrapper) {
    sopFileWrapper.addEventListener("click", function (e) {
      if (e.target.closest(".add-sop-file")) {
        const row = document.createElement("div");
        row.className = "input-group mb-2 sop-file-row";
        row.innerHTML = `
          <input type="file"
                 name="calibration_sop"
                 class="form-control sop-file-input"
                 accept=".pdf,.doc,.docx,.xlsx,.xls,.png,.jpg,.jpeg">
          <button type="button" class="btn btn-sm btn-danger remove-sop-file" title="Remove file input">
            <i class="fas fa-times"></i>
          </button>
        `;
        sopFileWrapper.appendChild(row);
      }

      if (e.target.closest(".remove-sop-file")) {
        const rows = sopFileWrapper.querySelectorAll(".sop-file-row");
        if (rows.length > 1) {
          e.target.closest(".sop-file-row").remove();
          refreshSopFilePreview();
        }
      }
    });

    sopFileWrapper.addEventListener("change", function (e) {
      if (e.target.classList.contains("sop-file-input")) {
        refreshSopFilePreview();
      }
    });
  }

  if (childGaugeWrapper) {
    childGaugeWrapper.addEventListener("click", function (e) {
      if (e.target.closest(".add-child-gauge")) {
        const row = document.createElement("div");
        row.className = "input-group mb-2 child-gauge-row";
        row.innerHTML = `
          <input type="text"
                 name="childgauges[]"
                 class="form-control child-gauge-input"
                 placeholder="Enter Child Gauge"
                 autocomplete="off">
          <button type="button" class="btn btn-sm btn-danger remove-child-gauge" title="Remove child gauge">
            <i class="fas fa-times"></i>
          </button>
        `;
        childGaugeWrapper.appendChild(row);
      }

      if (e.target.closest(".remove-child-gauge")) {
        e.target.closest(".child-gauge-row").remove();
      }
    });
  }

  document.addEventListener("input", function (e) {
    if (e.target.classList.contains("child-gauge-input")) {
      e.target.value = e.target.value.toUpperCase();
    }
  });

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

  const form = document.getElementById("assetForm");
  if (form) {
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      if (!validateSopFiles()) return;

      Swal.fire({
        title: "Are you sure?",
        text: "Do you want to add this Instrument?",
        icon: "question",
        showCancelButton: true,
        confirmButtonText: "Yes, Submit",
        cancelButtonText: "Cancel",
      }).then((result) => {
        if (result.isConfirmed) {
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
                  refreshSopFilePreview();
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
