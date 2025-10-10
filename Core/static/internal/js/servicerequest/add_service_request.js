document.addEventListener("DOMContentLoaded", function () {
  const today = new Date().toISOString().split("T")[0];
  const form = document.getElementById("assetForm");

  // Flatpickr initialization
  flatpickr("#error_date", {
    dateFormat: "Y-m-d",
    allowInput: true,
  });

  flatpickr("#requested_date", {
    dateFormat: "Y-m-d",
    defaultDate: today,
    clickOpens: false,
  });

  flatpickr("#schedule_date", {
    enableTime: true,
    dateFormat: "Y-m-d H:i",
    allowInput: true,
  });

  // Prevent accidental Enter key submission (non-textarea)
  form.addEventListener("keydown", function (event) {
    if (event.key === "Enter" && event.target.tagName !== "TEXTAREA") {
      event.preventDefault();
    }
  });

  // Submit button confirmation + validation
  document
    .querySelector('button[type="submit"]')
    .addEventListener("click", function (e) {
      e.preventDefault();

      if (!form.checkValidity()) {
        form.reportValidity();
        return;
      }

      const errorDateStr = document.getElementById("error_date").value;
      const requestDateStr = document.getElementById("requested_date").value;
      const scheduleDateStr = document.getElementById("schedule_date").value;

      if (!errorDateStr || !requestDateStr) return;

      const errorDate = new Date(errorDateStr);
      const requestDate = new Date(requestDateStr);
      const scheduleDate = scheduleDateStr ? new Date(scheduleDateStr) : null;

      if (errorDate > requestDate) {
        Swal.fire({
          icon: "error",
          title: "Invalid Dates",
          text: "Error Date cannot be after Request Date.",
          confirmButtonColor: "#d33",
        });
        return;
      }

      if (scheduleDate && scheduleDate <= requestDate) {
        Swal.fire({
          icon: "error",
          title: "Invalid Schedule",
          text: "Schedule Date must be after Request Date.",
          confirmButtonColor: "#d33",
        });
        return;
      }

      Swal.fire({
        title: "Confirm Save",
        text: "Do you want to save this service request?",
        icon: "question",
        showCancelButton: true,
        confirmButtonColor: "#3085d6",
        cancelButtonColor: "#d33",
        confirmButtonText: "Yes, save it!",
        cancelButtonText: "Cancel",
      }).then((result) => {
        if (result.isConfirmed) {
          form.submit();
        }
      });
    });
});
