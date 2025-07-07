document.addEventListener("DOMContentLoaded", function () {
  // 1. DataTable Initialization (with jQuery)
  if (typeof $ !== "undefined" && $("#calibrationTable").length) {
    $("#calibrationTable").DataTable();
  }

  // 2. Flatpickr Initialization
  const calibrationDateInput = document.getElementById("calibration_date");
  const nextCalibDateInput = document.getElementById("next_calibration_date");

  if (calibrationDateInput) {
    const today = new Date().toISOString().split("T")[0];
    calibrationDateInput.value = today;

    flatpickr(calibrationDateInput, {
      dateFormat: "Y-m-d",
      defaultDate: today,
    });
  }

  if (nextCalibDateInput) {
    flatpickr(nextCalibDateInput, {
      dateFormat: "Y-m-d",
      allowInput: true,
    });
  }

  // 3. Prevent Form Submission on Enter
  const form = document.getElementById("assetForm");
  if (form) {
    form.addEventListener("keydown", function (event) {
      if (event.key === "Enter" && event.target.tagName !== "TEXTAREA") {
        event.preventDefault();
      }
    });
  }

  // 4. Delete Button Confirmation
  const calibTable = document.getElementById("calibrationTable");
  if (calibTable) {
    calibTable.addEventListener("click", function (e) {
      const target = e.target.closest(".btn-delete-calib");
      if (target) {
        const confirmed = confirm(
          "Are you sure you want to delete this calibration record?"
        );
        if (!confirmed) {
          e.preventDefault();
        }
      }
    });
  }

  // 5. Auto-calculate next calibration date if tool_id exists
  const toolIdInput = document.getElementById("tool_id");
  if (toolIdInput && nextCalibDateInput) {
    const toolId = toolIdInput.value.trim();
    if (toolId) {
      fetch(`/get-frequency/?tool_id=${toolId}`)
        .then((response) => response.json())
        .then((data) => {
          if (data.frequency && data.unit) {
            const freq = parseInt(data.frequency);
            const unit = data.unit;
            const nextDate = new Date();

            if (unit === "days") {
              nextDate.setDate(nextDate.getDate() + freq);
            } else if (unit === "months") {
              nextDate.setMonth(nextDate.getMonth() + freq);
            } else if (unit === "years") {
              nextDate.setFullYear(nextDate.getFullYear() + freq);
            }

            const formattedDate = nextDate.toISOString().split("T")[0];
            nextCalibDateInput.value = formattedDate;
          } else {
            alert("Tool not found or incomplete frequency data.");
          }
        })
        .catch((error) => {
          console.error("Error fetching calibration frequency:", error);
        });
    }
  }
});
