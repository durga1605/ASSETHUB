document.addEventListener("DOMContentLoaded", function () {
  const container = document.getElementById("process-container");

  document
    .querySelector(".add-process-btn")
    .addEventListener("click", function () {
      let newRow = document.querySelector(".process-row").cloneNode(true);
      newRow.querySelectorAll("input").forEach((input) => (input.value = "")); // clear values
      container.appendChild(newRow);
    });

  container.addEventListener("click", function (e) {
    if (e.target.classList.contains("remove-process-btn")) {
      e.preventDefault();

      const allRows = container.querySelectorAll(".process-row");
      if (allRows.length === 1) {
        Swal.fire({
          icon: "warning",
          title: "At least one reference is required.",
          text: "You cannot remove the last process row.",
          confirmButtonColor: "#3085d6",
          confirmButtonText: "OK",
        });
        return;
      }

      Swal.fire({
        title: "Are you sure?",
        text: "This process row will be removed.",
        icon: "warning",
        showCancelButton: true,
        confirmButtonColor: "#d33",
        cancelButtonColor: "#6c757d",
        confirmButtonText: "Yes, remove it!",
      }).then((result) => {
        if (result.isConfirmed) {
          e.target.closest(".process-row").remove();
          Swal.fire("Removed!", "The process row has been deleted.", "success");
        }
      });
    }
  });
});
document.querySelector(".form-card").addEventListener("submit", function (e) {
  e.preventDefault(); // prevent default submission

  Swal.fire({
    title: "Confirm Submission",
    text: "Are you sure you want to submit this tool data?",
    icon: "question",
    showCancelButton: true,
    confirmButtonColor: "#3085d6",
    cancelButtonColor: "#6c757d",
    confirmButtonText: "Yes, submit it!",
    cancelButtonText: "Cancel",
  }).then((result) => {
    if (result.isConfirmed) {
      e.target.submit(); // proceed with form submission
    }
  });
});
