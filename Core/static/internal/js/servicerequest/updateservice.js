document.addEventListener("DOMContentLoaded", function () {
  const hasSwal = typeof Swal !== "undefined";
  const showError = (message) => {
    if (hasSwal) {
      Swal.fire({ icon: "error", title: "Error", text: message });
      return;
    }
    alert(message);
  };
  const showConfirm = (message) => {
    if (hasSwal) {
      return Swal.fire({
        icon: "warning",
        title: "Are you sure?",
        text: message,
        showCancelButton: true,
        confirmButtonText: "Yes, continue",
        cancelButtonText: "Cancel",
      });
    }
    return Promise.resolve({ isConfirmed: confirm(message) });
  };
  const showDjangoMessages = () => {
    const wrapper = document.getElementById("serviceUpdateMessages");
    if (!wrapper) {
      return;
    }
    const rows = wrapper.querySelectorAll("div[data-text]");
    rows.forEach((row) => {
      const text = row.getAttribute("data-text") || "";
      const tag = (row.getAttribute("data-tag") || "").toLowerCase();
      if (!text) {
        return;
      }
      let icon = "info";
      if (tag.includes("success")) {
        icon = "success";
      } else if (tag.includes("error")) {
        icon = "error";
      } else if (tag.includes("warning")) {
        icon = "warning";
      }

      if (hasSwal) {
        Swal.fire({
          position: "center",
          icon,
          title: text,
          confirmButtonText: "OK",
        });
      } else {
        alert(text);
      }
    });
  };

  // Flatpickr for endDate
  flatpickr("#endDate", {
    enableTime: true,
    dateFormat: "Y-m-d H:i",
    allowInput: true,
  });

  // Calculate total hours
  const startInput = document.getElementById("startDate");
  const endInput = document.getElementById("endDate");
  const totalHoursInput = document.getElementById("total_hours");

  if (endInput && totalHoursInput && startInput) {
    endInput.addEventListener("change", function () {
      const start = new Date(startInput.value);
      const end = new Date(endInput.value);

      if (!isNaN(start) && !isNaN(end) && end > start) {
        const ms = end - start;
        const hours = Math.round((ms / (1000 * 60 * 60)) * 100) / 100;
        totalHoursInput.value = hours;
      } else {
        totalHoursInput.value = "";
      }
    });
  }

  // Prevent form submission on Enter
  const assetForm = document.getElementById("assetForm");
  if (assetForm) {
    assetForm.addEventListener("keydown", function (event) {
      if (event.key === "Enter" && event.target.tagName !== "TEXTAREA") {
        event.preventDefault();
      }
    });
  }

  // Delete confirmation
  const deleteForms = document.querySelectorAll(".delete-form");
  deleteForms.forEach((form) => {
    form.addEventListener("submit", async function (e) {
      e.preventDefault();
      const result = await showConfirm("Delete this service task?");
      if (!result.isConfirmed) {
        e.preventDefault();
        return;
      }
      form.submit();
    });
  });

  // Validate task form before submit
  const taskForm = document
    .querySelector(
      'form[action*="clear_service_request"] input[name="form_type"][value="task_form"]',
    )
    ?.closest("form");

  if (taskForm) {
    taskForm.addEventListener("submit", function (e) {
      const startDate = new Date(document.getElementById("startDate").value);
      const endDate = new Date(document.getElementById("endDate").value);
      const totalHours = parseFloat(
        document.getElementById("total_hours").value,
      );
      const statusBefore = document
        .querySelector('[name="status_before"]')
        ?.value.trim();
      const statusAfter = document
        .querySelector('[name="status_after"]')
        ?.value.trim();
      const serviceType = document
        .querySelector('[name="service_type_details"]')
        ?.value.trim();
      const completedBy = document
        .querySelector('[name="completed_by_name"]')
        ?.value.trim();
      const toolSpare = document
        .querySelector('[name="tool_spare_id"]')
        ?.value.trim();

      if (isNaN(startDate) || isNaN(endDate) || endDate <= startDate) {
        showError("End Date must be after Start Date.");
        e.preventDefault();
        return;
      }

      if (statusAfter === statusBefore) {
        showError(
          "Machine Status After must be different from Machine Status Before.",
        );
        e.preventDefault();
        return;
      }

      if (isNaN(totalHours) || totalHours <= 0) {
        showError("Total hours must be a positive number.");
        e.preventDefault();
        return;
      }

      if (!serviceType || !completedBy || !toolSpare) {
        showError(
          "Service type, completed by name, and tool/spares are required.",
        );
        e.preventDefault();
      }
    });
  }

  const clearRequestForm = document
    .querySelector('input[name="form_type"][value="clear_request_form"]')
    ?.closest("form");
  if (clearRequestForm) {
    clearRequestForm.addEventListener("submit", async function (e) {
      e.preventDefault();
      const result = await showConfirm(
        "Clear request now? This marks request as Completed.",
      );
      if (!result.isConfirmed) {
        return;
      }
      clearRequestForm.submit();
    });
  }

  showDjangoMessages();
});
