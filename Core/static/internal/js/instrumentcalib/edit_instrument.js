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

flatpickr("#purchase_date", { dateFormat: "Y-m-d" });
flatpickr("#calibration_date", { dateFormat: "Y-m-d" });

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

  const form = document.getElementById("editInstrumentForm");
  if (form) {
    form.addEventListener("submit", function (e) {
      if (!validateFileInputs(".sop-file-input", "Calibration SOP")) {
        e.preventDefault();
        return;
      }
      if (!validateFileInputs(".child-gauge-input", "Child Gauges")) {
        e.preventDefault();
      }
    });
  }
});
