document.addEventListener("DOMContentLoaded", function () {
  new SlimSelect({ select: ".tool-select" });

  const container = document.getElementById("tool-container");

  // Read rendered options from hidden div
  const toolOptions = document.getElementById("tool-options").innerHTML;

  document
    .getElementById("add-tool-btn")
    .addEventListener("click", function () {
      const newRow = document.createElement("div");
      newRow.classList.add("row", "g-3", "align-items-end", "tool-row", "mb-3");

      newRow.innerHTML = `
      <div class="col-md-10">
          <label class="form-label fw-bold">Select an Element:</label>
          <select name="tools" class="form-control tool-select" required>
              ${toolOptions}
          </select>
      </div>
      <div class="col-md-2 text-end">
          <button type="button" class="btn btn-sm btn-danger remove-tool-btn">
              <i class="fas fa-trash"></i>
          </button>
      </div>
    `;

      container.appendChild(newRow);

      // reinitialize SlimSelect
      new SlimSelect({ select: newRow.querySelector("select") });
    });
});
document.addEventListener("DOMContentLoaded", function () {
  // Remove tool row with confirmation
  container.addEventListener("click", function (e) {
    if (e.target.closest(".remove-tool-btn")) {
      const allRows = container.querySelectorAll(".tool-row");
      if (allRows.length === 1) {
        Swal.fire({
          icon: "warning",
          title: "At least one tool is required.",
          text: "You cannot remove the last tool row.",
          confirmButtonColor: "#3085d6",
          confirmButtonText: "OK",
        });
        return;
      }

      Swal.fire({
        title: "Are you sure?",
        text: "This tool will be removed.",
        icon: "warning",
        showCancelButton: true,
        confirmButtonColor: "#d33",
        cancelButtonColor: "#6c757d",
        confirmButtonText: "Yes, remove it!",
      }).then((result) => {
        if (result.isConfirmed) {
          e.target.closest(".tool-row").remove();
          Swal.fire("Removed!", "The tool has been deleted.", "success");
        }
      });
    }
  });

  // Confirm form submission
  document
    .getElementById("toolset-form")
    .addEventListener("submit", function (e) {
      e.preventDefault();
      Swal.fire({
        title: "Confirm Save",
        text: "Do you want to save this tool set?",
        icon: "question",
        showCancelButton: true,
        confirmButtonColor: "#3085d6",
        cancelButtonColor: "#6c757d",
        confirmButtonText: "Yes, save it!",
        cancelButtonText: "Cancel",
      }).then((result) => {
        if (result.isConfirmed) {
          e.target.submit();
        }
      });
    });
});
