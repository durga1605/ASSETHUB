document.addEventListener("DOMContentLoaded", function () {
  // Flatpickr for endDate
  flatpickr("#endDate", {
    enableTime: true,
    dateFormat: "Y-m-d H:i",
    allowInput: true,
  });

  // Set current datetime to startDate
  const startInput = document.getElementById("startDate");
  if (startInput) {
    const now = new Date();
    const formattedNow = now.toISOString().slice(0, 16).replace("T", " ");
    startInput.value = formattedNow;
  }

  // Calculate total hours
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
    form.addEventListener("submit", function (e) {
      if (!confirm("Are you sure you want to delete this task?")) {
        e.preventDefault();
      }
    });
  });

  // Validate task form before submit
  const taskForm = document
    .querySelector(
      'form[action*="clear_service_request"] input[name="form_type"][value="task_form"]'
    )
    ?.closest("form");

  if (taskForm) {
    taskForm.addEventListener("submit", function (e) {
      const startDate = new Date(document.getElementById("startDate").value);
      const endDate = new Date(document.getElementById("endDate").value);
      const totalHours = parseFloat(
        document.getElementById("total_hours").value
      );
      const statusBefore = document
        .querySelector('[name="status_before"]')
        ?.value.trim();
      const statusAfter = document
        .querySelector('[name="status_after"]')
        ?.value.trim();

      if (isNaN(startDate) || isNaN(endDate) || endDate <= startDate) {
        alert("End Date must be after Start Date.");
        e.preventDefault();
        return;
      }

      if (statusAfter === statusBefore) {
        alert(
          "Machine Status After must be different from Machine Status Before."
        );
        e.preventDefault();
        return;
      }

      if (isNaN(totalHours) || totalHours <= 0) {
        alert("Total hours must be a positive number.");
        e.preventDefault();
        return;
      }
    });
  }
});
