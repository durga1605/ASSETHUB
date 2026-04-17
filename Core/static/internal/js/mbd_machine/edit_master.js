document.addEventListener("DOMContentLoaded", function () {
  // DOC BUTTON TOGGLE
  document.querySelectorAll(".doc-btn").forEach((btn) => {
    btn.addEventListener("click", function () {
      document
        .querySelectorAll(".doc-panel")
        .forEach((p) => (p.style.display = "none"));
      const panel = document.getElementById("panel-" + this.dataset.key);
      if (panel) {
        panel.style.display = "block";
      }
    });
  });

  // DELETE DOC
  document.body.addEventListener("click", function (e) {
    if (!e.target.classList.contains("delete-icon")) return;

    const id = e.target.dataset.id;
    if (!id) return;

    Swal.fire({
      title: "Delete document?",
      text: "This file will be removed permanently.",
      icon: "warning",
      showCancelButton: true,
      confirmButtonText: "Yes, delete",
    }).then((result) => {
      if (!result.isConfirmed) return;

      const row = document.getElementById("doc-" + id);
      if (row) {
        row.style.display = "none";
      }

      const input = document.createElement("input");
      input.type = "hidden";
      input.name = "delete_docs[]";
      input.value = id;

      const deleteContainer = document.getElementById("deleteContainer");
      if (deleteContainer) {
        deleteContainer.appendChild(input);
      }
    });
  });

  const form = document.getElementById("machineForm");
  if (form) {
    form.addEventListener("submit", function (e) {
      e.preventDefault();

      Swal.fire({
        title: "Save Changes?",
        text: "All modifications will be saved.",
        showCancelButton: true,
        confirmButtonText: "Yes, Save",
        cancelButtonText: "Cancel",
        confirmButtonColor: "#000",
        cancelButtonColor: "#6c757d",
      }).then((result) => {
        if (result.isConfirmed) {
          const pageLoader = document.getElementById("pageLoader");
          if (pageLoader) {
            pageLoader.style.display = "flex";
          }
          form.submit();
        }
      });
    });
  }

  const machineUniqueIdInput = document.querySelector(
    'input[name="machine_unique_id"]',
  );
  let checkTimeout;
  if (machineUniqueIdInput) {
    const checkUrl = machineUniqueIdInput.dataset.checkUrl;
    if (checkUrl) {
      machineUniqueIdInput.addEventListener("input", function () {
        clearTimeout(checkTimeout);
        const value = this.value.trim();
        if (value === "") return;

        checkTimeout = setTimeout(function () {
          fetch(`${checkUrl}?machine_id=${encodeURIComponent(value)}`)
            .then((response) => response.json())
            .then((data) => {
              if (data.exists) {
                Swal.fire({
                  icon: "warning",
                  title: "Duplicate Machine ID",
                  text: "Machine with this unique ID already exists.",
                  timer: 3000,
                  showConfirmButton: false,
                });
              }
            })
            .catch((error) => console.error("Error:", error));
        }, 2000);
      });
    }
  }

  const duplicateError = document.getElementById("duplicateError");
  if (duplicateError && duplicateError.dataset.active === "true") {
    Swal.fire({
      icon: "error",
      title: "Duplicate Machine ID",
      text: "Machine with this unique ID already exists.",
    });
  }

  document.querySelectorAll(".success-message").forEach(function (messageEl) {
    const text = messageEl.textContent.trim();
    if (text) {
      Swal.fire({
        icon: "success",
        title: "Success",
        text: text,
        timer: 2000,
        showConfirmButton: false,
      });
    }
  });
});
