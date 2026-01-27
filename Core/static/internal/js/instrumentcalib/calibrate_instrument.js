document.addEventListener("DOMContentLoaded", function () {
  const today = new Date();
  const sevenDaysAgo = new Date();
  sevenDaysAgo.setDate(today.getDate() - 7);

  flatpickr("#calibration_date", {
    dateFormat: "Y-m-d",
    maxDate: today, // ❌ No future dates
    minDate: sevenDaysAgo, // ✅ Only last 7 days
    allowInput: false,
  });
});

document
  .getElementById("calibrateForm")
  .addEventListener("submit", function (e) {
    e.preventDefault();
    /* ================= FILE SIZE CHECK (BEFORE CONFIRMATION) ================= */
    const fileInput = document.querySelector('input[name="certificate"]');
    const MAX_SIZE_BYTES = 7 * 1024 * 1024;

    if (fileInput && fileInput.files.length > 0) {
      const file = fileInput.files[0];

      if (file.size > MAX_SIZE_BYTES) {
        Swal.fire({
          icon: "error",
          title: "File Too Large",
          text: "Certificate file size must not exceed 7 MB.",
        });
        return; // ❌ STOP SUBMIT FLOW
      }
    }

    let missingFields = [];

    // Check text inputs
    document
      .querySelectorAll("#calibrateForm input[required]")
      .forEach(function (input) {
        if (!input.value) {
          let label = input
            .closest(".form-group")
            .querySelector("label")
            .innerText.replace("*", "");
          missingFields.push(label.trim());
        }
      });

    // Check selects
    document
      .querySelectorAll("#calibrateForm select[required]")
      .forEach(function (select) {
        if (!select.value) {
          let label = select
            .closest(".form-group")
            .querySelector("label")
            .innerText.replace("*", "");
          missingFields.push(label.trim());
        }
      });

    if (missingFields.length > 0) {
      Swal.fire({
        icon: "error",
        title: "Missing Fields",
        html:
          "Please fill the following required fields:<br><b>" +
          missingFields.join(", ") +
          "</b>",
      });
      return false;
    }

    // Confirm submission
    Swal.fire({
      title: "Confirm Calibration?",
      text: "Do you want to submit this calibration record?",
      icon: "question",
      showCancelButton: true,
      confirmButtonText: "Yes, Submit",
      cancelButtonText: "Cancel",
    }).then((result) => {
      if (result.isConfirmed) {
        this.submit();
      }
    });
  });

document.addEventListener("DOMContentLoaded", function () {
  const masterDetailsWrapper = document.getElementById("masterDetailsWrapper");
  const masterFilesWrapper = document.getElementById("masterFilesWrapper");

  document
    .getElementById("addMasterDetail")
    .addEventListener("click", function () {
      const row = document.createElement("div");
      row.className = "input-group mb-2 master-detail-row";
      row.innerHTML = `
        <input type="text" name="master_details[]" class="form-control"
              placeholder="Enter master detail" required>
        <button type="button" class="btn btn-sm btn-danger remove-row">
            <i class="fas fa-times"></i>
        </button>
      `;

      // ✅ APPEND AT BOTTOM
      masterDetailsWrapper.appendChild(row);
    });
  document
    .getElementById("masterDetailsWrapper")
    .addEventListener("click", function (e) {
      const btn = e.target.closest(".remove-row");
      if (!btn) return;

      btn.closest(".master-detail-row").remove();
    });

  document
    .getElementById("addMasterFile")
    .addEventListener("click", function () {
      const row = document.createElement("div");
      row.className = "input-group mb-2 master-file-row";
      row.innerHTML = `
            <input type="file" name="master_files[]" class="form-control" required>
            <button type="button" class="btn btn-sm btn-danger remove-row">
                <i class="fas fa-times"></i>
            </button>
        `;

      // ✅ APPEND AT BOTTOM
      masterFilesWrapper.appendChild(row);
    });

  // REMOVE ROW
  document.addEventListener("click", function (e) {
    if (e.target.closest(".remove-row")) {
      e.target.closest(".input-group").remove();
    }
  });
  $('#calibrationForm input[type="text"], #calibrationForm textarea').on(
    "input",
    function () {
      this.value = this.value.toUpperCase();
    },
  );
  unitSelect.on("change", function () {
    if (this.value === "months" || this.value === "years") {
      freqInput.attr("max", 1);
    } else {
      freqInput.removeAttr("max");
    }
  });
});
