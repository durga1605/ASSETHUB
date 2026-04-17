document.addEventListener("DOMContentLoaded", function () {
  const dataElement = document.getElementById("calibrate-instrument-data");
  const dataset = dataElement
    ? JSON.parse(dataElement.textContent || "{}")
    : {};

  const masterDueDates = dataset.master_due_dates || {};
  const messages = Array.isArray(dataset.messages) ? dataset.messages : [];

  const today = new Date();
  const sevenDaysAgo = new Date();
  sevenDaysAgo.setDate(today.getDate() - 7);

  if (typeof flatpickr === "function") {
    flatpickr("#calibration_date", {
      dateFormat: "Y-m-d",
      allowInput: false,
    });
  }

  const calibrateForm = document.getElementById("calibrateForm");
  if (calibrateForm) {
    calibrateForm.addEventListener("submit", function (e) {
      e.preventDefault();

      const todayString = new Date().toISOString().split("T")[0];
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

        if (dueDate < todayString) overdue.push(id);
        else if (dueDate === todayString) due.push(id);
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
        });
        return;
      }

      const fileInput = document.querySelector('input[name="certificate"]');
      const MAX_SIZE_BYTES = 7 * 1024 * 1024;

      if (
        fileInput &&
        fileInput.files.length &&
        fileInput.files[0].size > MAX_SIZE_BYTES
      ) {
        Swal.fire(
          "File Too Large",
          "Certificate must not exceed 7 MB.",
          "error",
        );
        return;
      }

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
  }

  const masterDetailsWrapper = document.getElementById("masterDetailsWrapper");
  const masterFilesWrapper = document.getElementById("masterFilesWrapper");

  const addMasterDetail = document.getElementById("addMasterDetail");
  if (addMasterDetail && masterDetailsWrapper) {
    addMasterDetail.addEventListener("click", function () {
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

      masterDetailsWrapper.appendChild(row);
    });
  }

  if (masterDetailsWrapper) {
    masterDetailsWrapper.addEventListener("click", function (e) {
      const btn = e.target.closest(".remove-row");
      if (!btn) return;
      btn.closest(".master-detail-row").remove();
    });
  }

  const addMasterFile = document.getElementById("addMasterFile");
  if (addMasterFile && masterFilesWrapper) {
    addMasterFile.addEventListener("click", function () {
      const row = document.createElement("div");
      row.className = "input-group mb-2 master-file-row";
      row.innerHTML = `
            <input type="file" name="master_files[]" class="form-control" required>
            <button type="button" class="btn btn-sm btn-danger remove-row">
                <i class="fas fa-times"></i>
            </button>
        `;
      masterFilesWrapper.appendChild(row);
    });
  }

  document.addEventListener("click", function (e) {
    const removeBtn = e.target.closest(".remove-row");
    if (removeBtn) {
      const inputGroup = removeBtn.closest(".input-group");
      if (inputGroup) inputGroup.remove();
    }
  });

  if (window.jQuery) {
    $("#calibrationForm input[type='text'], #calibrationForm textarea").on(
      "input",
      function () {
        this.value = this.value.toUpperCase();
      },
    );

    const statusSelect = $("select[name='status']");
    const reactionWrapper = $("#reactionPlanWrapper");
    const reactionSelect = $("#reaction_plan");

    function toggleReactionPlan() {
      if (statusSelect.val() === "FAIL") {
        reactionWrapper.removeClass("d-none");
        reactionSelect.prop("required", true);
      } else {
        reactionWrapper.addClass("d-none");
        reactionSelect.prop("required", false).val("");
      }
    }

    statusSelect.on("change", toggleReactionPlan);
    toggleReactionPlan();
  }

  if (messages.length && typeof Swal !== "undefined") {
    messages.forEach((message) => {
      Swal.fire(message);
    });
  }
});
