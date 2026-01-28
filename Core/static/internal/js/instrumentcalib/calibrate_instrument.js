document.addEventListener("DOMContentLoaded", function () {
  const today = new Date();
  const sevenDaysAgo = new Date();
  sevenDaysAgo.setDate(today.getDate() - 7);

  flatpickr("#calibration_date", {
    dateFormat: "Y-m-d",
    // maxDate: today, // ❌ No future dates
    // minDate: sevenDaysAgo, // ✅ Only last 7 days
    allowInput: false,
  });
});

document
  .getElementById("calibrateForm")
  .addEventListener("submit", function (e) {
    e.preventDefault();

    /* ================= MASTER DUE / OVERDUE (FIRST) ================= */

    const today = new Date().toISOString().split("T")[0];
    const selectedMasters = document.querySelectorAll(
      "select[name='master_details[]']",
    );

    let overdue = [];
    let due = [];

    selectedMasters.forEach((sel) => {
      const id = sel.value;
      if (!id) return;

      const dueDate = masterDueDates[id];
      if (!dueDate) return;

      if (dueDate < today) overdue.push(id);
      else if (dueDate === today) due.push(id);
    });

    if (overdue.length || due.length) {
      Swal.fire({
        title: "Calibration Alert",
        html: `
      ${overdue.length ? "<b>Overdue Instruments:</b><br>" + overdue.join(", ") + "<br><br>" : ""}
      ${due.length ? "<b>Due Today:</b><br>" + due.join(", ") : ""}
    `,
        icon: overdue.length ? "error" : "warning",
        confirmButtonText: "OK",
        allowOutsideClick: false,
        allowEscapeKey: false,
      }).then(() => {
        // user clicked OK – do nothing, just stay on page
      });

      return; // ⛔ submit never continues
    }

    /* ================= FILE SIZE ================= */

    const fileInput = document.querySelector('input[name="certificate"]');
    const MAX_SIZE_BYTES = 7 * 1024 * 1024;

    if (
      fileInput &&
      fileInput.files.length &&
      fileInput.files[0].size > MAX_SIZE_BYTES
    ) {
      Swal.fire("File Too Large", "Certificate must not exceed 7 MB.", "error");
      return;
    }

    /* ================= REQUIRED FIELDS ================= */

    let missingFields = [];

    document
      .querySelectorAll(
        "#calibrateForm input[required], #calibrateForm select[required]",
      )
      .forEach((el) => {
        if (!el.value) {
          const label = el
            .closest(".form-group")
            ?.querySelector("label")
            ?.innerText.replace("*", "");
          if (label) missingFields.push(label.trim());
        }
      });

    if (missingFields.length) {
      Swal.fire({
        icon: "error",
        title: "Missing Fields",
        html: "Please fill:<br><b>" + missingFields.join(", ") + "</b>",
      });
      return;
    }

    /* ================= CONFIRM ONLY IF EVERYTHING IS CLEAN ================= */

    Swal.fire({
      title: "Confirm Calibration?",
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
      const template = document.getElementById("masterTemplate").innerHTML;

      row.innerHTML = `
        <select name="master_details[]" class="form-select" required>
            ${template}
        </select>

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
