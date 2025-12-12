document.addEventListener("DOMContentLoaded", function () {
  const toolIdInput = document.getElementById("tool_id");
  const purchaseDateInput = document.getElementById("purchase_date");
  const calibrationDateInput = document.getElementById("calibration_date");
  const frequencyInput = document.getElementById("calibration_frequency");
  const unitSelect = document.getElementById("calibration_unit");
  const form = document.getElementById("assetForm");

  // Apply flatpickr to purchase_date
  flatpickr(purchaseDateInput, {
    dateFormat: "Y-m-d",
    allowInput: true,
  });

  // Auto-calculate next calibration date
  function calculateCalibrationDate() {
    const purchaseDate = purchaseDateInput.value;
    const frequency = parseInt(frequencyInput.value);
    const unit = unitSelect.value;

    if (purchaseDate && frequency && !isNaN(frequency)) {
      const date = new Date(purchaseDate);

      if (unit === "days") {
        date.setDate(date.getDate() + frequency);
      } else if (unit === "months") {
        date.setMonth(date.getMonth() + frequency);
      } else if (unit === "years") {
        date.setFullYear(date.getFullYear() + frequency);
      }

      const formatted = date.toISOString().split("T")[0];
      calibrationDateInput.value = formatted;
    }
    else {
      calibrationDateInput.value = "";
    }
  }

  [purchaseDateInput, frequencyInput, unitSelect].forEach((el) => {
    el.addEventListener("change", calculateCalibrationDate);
  });

  toolIdInput.addEventListener("blur", function () {
    const toolId = toolIdInput.value.trim();
    if (toolId) {
      fetch(`/get-tool-info/?tool_id=${toolId}`)
        .then((response) => response.json())
        .then((data) => {
          if (data.exists) {
            // Tool already exists
            purchaseDateInput.value = data.purchase_date;
            purchaseDateInput.readOnly = true;
            calibrationDateInput.value =
              data.last_calibration_date || "Not available";
          } else {
            // New tool
            purchaseDateInput.value = "";
            purchaseDateInput.readOnly = false;
            calibrationDateInput.value = "";
          }
        });
    }
  });

  // Prevent form submission on Enter (except in textareas)
  if (form) {
    form.addEventListener("keydown", function (event) {
      if (event.key === "Enter" && event.target.tagName !== "TEXTAREA") {
        event.preventDefault();
      }
    });
  }

  calculateCalibrationDate(); // Initial calculation
});
