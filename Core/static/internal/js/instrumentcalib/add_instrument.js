const MAX_INSTRUMENT_FILE_SIZE = 7 * 1024 * 1024;

function refreshFilePreview(inputSelector, previewId) {
  const preview = document.getElementById(previewId);
  if (!preview) return;

  preview.innerHTML = "";
  document.querySelectorAll(inputSelector).forEach((input, index) => {
    const file = input.files && input.files[0];
    if (!file) return;

    const item = document.createElement("li");
    item.className = "sop-file-preview-item";
    item.textContent = `${index + 1}. ${file.name} (${(file.size / 1024 / 1024).toFixed(2)} MB)`;
    preview.appendChild(item);
  });
}

function validateFileInputs(inputSelector, label) {
  const inputs = document.querySelectorAll(inputSelector);
  for (const input of inputs) {
    const file = input.files && input.files[0];
    if (file && file.size > MAX_INSTRUMENT_FILE_SIZE) {
      Swal.fire({
        icon: "error",
        title: "File Too Large",
        text: `"${file.name}" exceeds 7 MB for ${label}. Please choose a smaller file.`,
      });
      return false;
    }
  }
  return true;
}

function bindMultiFileRows(wrapperId, options) {
  const wrapper = document.getElementById(wrapperId);
  if (!wrapper) return;

  wrapper.addEventListener("click", function (e) {
    if (e.target.closest(options.addSelector)) {
      const row = document.createElement("div");
      row.className = `input-group mb-2 ${options.rowClass}`;
      row.innerHTML = `
        <input type="file"
               name="${options.inputName}"
               class="form-control ${options.inputClass}"
               accept=".pdf,.doc,.docx,.xlsx,.xls,.png,.jpg,.jpeg">
        <button type="button" class="btn btn-sm btn-danger ${options.removeClass}" title="Remove file input">
          <i class="fas fa-times"></i>
        </button>
      `;
      wrapper.appendChild(row);
    }

    if (e.target.closest(`.${options.removeClass}`)) {
      const rows = wrapper.querySelectorAll(`.${options.rowClass}`);
      if (rows.length > 1) {
        e.target.closest(`.${options.rowClass}`).remove();
        refreshFilePreview(`.${options.inputClass}`, options.previewId);
      }
    }
  });

  wrapper.addEventListener("change", function (e) {
    if (e.target.classList.contains(options.inputClass)) {
      refreshFilePreview(`.${options.inputClass}`, options.previewId);
    }
  });
}

document.addEventListener("DOMContentLoaded", function () {
  bindMultiFileRows("sopFileWrapper", {
    addSelector: ".add-sop-file",
    removeClass: "remove-sop-file",
    rowClass: "sop-file-row",
    inputName: "calibration_sop",
    inputClass: "sop-file-input",
    previewId: "sopFilePreview",
  });

  bindMultiFileRows("childGaugeWrapper", {
    addSelector: ".add-child-gauge",
    removeClass: "remove-child-gauge",
    rowClass: "child-gauge-row",
    inputName: "child_gauges",
    inputClass: "child-gauge-input",
    previewId: "childGaugePreview",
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
      if (!validateFileInputs(".sop-file-input", "Calibration SOP")) return;
      if (!validateFileInputs(".child-gauge-input", "Child Gauges")) return;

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
                  refreshFilePreview(".sop-file-input", "sopFilePreview");
                  refreshFilePreview(".child-gauge-input", "childGaugePreview");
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
