flatpickr("#calibration_date", {
  dateFormat: "Y-m-d",
  allowInput: true,
});

document
  .getElementById("calibrateForm")
  .addEventListener("submit", function (e) {
    e.preventDefault();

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
