document.addEventListener("DOMContentLoaded", function () {
  flatpickr("#purchase_date", {
    dateFormat: "Y-m-d", // Matches HTML5 'date' input format
    allowInput: true,
  });
});

document.addEventListener("DOMContentLoaded", function () {
  const form = document.getElementById("assetForm");

  form.addEventListener("keydown", function (event) {
    if (event.key === "Enter" && event.target.tagName !== "TEXTAREA") {
      event.preventDefault(); // Prevent form submission on Enter
    }
  });
});

function calculateNextCalibrationDate() {
  const purchaseDate = document.getElementById("purchase_date").value;
  const frequency = parseInt(
    document.getElementById("calibration_frequency").value
  );
  const unit = document.getElementById("calibration_unit").value;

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
    document.getElementById("next_calibration_date").value = formatted;
  } else {
    document.getElementById("next_calibration_date").value = "";
  }
}

document.addEventListener("DOMContentLoaded", function () {
  ["purchase_date", "calibration_frequency", "calibration_unit"].forEach(
    (id) => {
      const el = document.getElementById(id);
      if (el) el.addEventListener("change", calculateNextCalibrationDate);
    }
  );
  calculateNextCalibrationDate(); // Initial run
});
