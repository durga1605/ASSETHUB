document.addEventListener("DOMContentLoaded", function () {
  const today = new Date().toISOString().split("T")[0];
  const dateInput = document.getElementById("date");
  if (dateInput) {
    dateInput.value = today;
  }

  document
    .querySelectorAll("#stockWiseForm input[type='number']")
    .forEach(function (el) {
      el.addEventListener("input", function () {
        if (this.value < 0) this.value = 0;
      });
    });

  const form = document.getElementById("stockWiseForm");
  if (form) {
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      Swal.fire({
        title: "Are you sure?",
        text: "Do you want to add this Stock Wise Tray record?",
        icon: "question",
        showCancelButton: true,
        confirmButtonText: "Yes, Submit",
        cancelButtonText: "Cancel",
      }).then((result) => {
        if (result.isConfirmed) {
          form.submit();
        }
      });
    });
  }
});
