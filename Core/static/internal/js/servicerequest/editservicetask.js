document.addEventListener("DOMContentLoaded", function () {
  const form = document.getElementById("editTaskForm");

  if (form) {
    // Prevent Enter key from submitting (except in textarea)
    form.addEventListener("keydown", function (event) {
      if (event.key === "Enter" && event.target.tagName !== "TEXTAREA") {
        event.preventDefault();
      }
    });

    // Form submission validation
    form.addEventListener("submit", function (e) {
      const startDate = new Date(document.getElementById("startDate").value);
      const endDate = new Date(document.getElementById("endDate").value);
      const totalHours = parseFloat(
        document.getElementById("total_hours").value
      );
      const statusBefore = form
        .querySelector('[name="status_before"]')
        .value.trim();
      const statusAfter = document.getElementById("statusAfter").value;

      let valid = true;

      // Validation 1: End must be after Start
      if (isNaN(startDate) || isNaN(endDate) || endDate <= startDate) {
        alert("End Date must be after Start Date.");
        valid = false;
      }

      // Validation 2: Status must differ
      if (statusAfter === statusBefore) {
        alert(
          "Machine Status After must be different from Machine Status Before."
        );
        valid = false;
      }

      // Validation 3: Positive total hours
      if (isNaN(totalHours) || totalHours <= 0) {
        alert("Total hours must be a positive number.");
        valid = false;
      }

      if (!valid) {
        e.preventDefault();
      }
    });

    // Auto calculate total hours
    const calcTotalHours = () => {
      const start = new Date(document.getElementById("startDate").value);
      const end = new Date(document.getElementById("endDate").value);
      if (!isNaN(start) && !isNaN(end) && end > start) {
        const diffMs = end - start;
        const hours = Math.round((diffMs / 1000 / 60 / 60) * 100) / 100;
        document.getElementById("total_hours").value = hours;
      } else {
        document.getElementById("total_hours").value = "";
      }
    };

    document
      .getElementById("startDate")
      .addEventListener("change", calcTotalHours);
    document
      .getElementById("endDate")
      .addEventListener("change", calcTotalHours);
  }
});
