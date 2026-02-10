document.addEventListener("DOMContentLoaded", function () {
  const labelList = document.getElementById("labelList");
  const addLabelBtn = document.getElementById("addLabelBtn");
  const form = document.getElementById("templateForm");
  const saveUrl = form.dataset.saveUrl;

  function getCSRFToken() {
    const csrfInput = form.querySelector('input[name="csrfmiddlewaretoken"]');
    return csrfInput ? csrfInput.value : "";
  }

  function createLabelInput() {
    const container = document.createElement("div");
    container.className =
      "d-flex align-items-center mb-2 gap-2 label-input-group";

    const labelInput = document.createElement("input");
    labelInput.type = "text";
    labelInput.name = "labels[]";
    labelInput.placeholder = "Checklist Label";
    labelInput.className = "form-control checklist-label";

    const fileInput = document.createElement("input");
    fileInput.type = "file";
    fileInput.name = "images[]";
    fileInput.className = "form-control checklist-file";

    const removeBtn = document.createElement("button");
    removeBtn.type = "button";
    removeBtn.className = "btn btn-danger btn-sm remove-btn";
    removeBtn.textContent = "×";

    container.appendChild(labelInput);
    container.appendChild(fileInput);
    container.appendChild(removeBtn);

    return container;
  }

  // Add initial row
  labelList.appendChild(createLabelInput());

  // Add new row
  addLabelBtn.addEventListener("click", function () {
    labelList.appendChild(createLabelInput());
  });

  // Remove row
  labelList.addEventListener("click", function (e) {
    if (e.target && e.target.classList.contains("remove-btn")) {
      e.target.closest(".label-input-group").remove();
    }
  });

  // Submit form
  form.addEventListener("submit", function (e) {
    e.preventDefault();

    const labelGroups = document.querySelectorAll(".label-input-group");
    let hasEmptyRow = false;

    labelGroups.forEach((group) => {
      const labelInput = group.querySelector("input[name='labels[]']");
      const fileInput = group.querySelector("input[name='images[]']");
      const label = labelInput.value.trim();
      const file = fileInput.value.trim();

      if (label === "" && file === "") {
        hasEmptyRow = true;
        labelInput.classList.add("is-invalid");
      } else {
        labelInput.classList.remove("is-invalid");
      }
    });

    if (hasEmptyRow) {
      Swal.fire({
        icon: "warning",
        title: "Empty Checklist Row",
        text: "Please fill in checklist labels or remove empty rows before saving.",
        confirmButtonColor: "#d33",
      });
      return;
    }

    const formData = new FormData(form);

    fetch(saveUrl, {
      method: "POST",
      body: formData,
      headers: {
        "X-CSRFToken": getCSRFToken(),
      },
    })
      .then((response) => response.json())
      .then((data) => {
        if (data.status === "success") {
          Swal.fire({
            icon: "success",
            title: "Template Saved",
            text: "Your checklist template has been saved successfully.",
            timer: 2000,
            showConfirmButton: false,
          });
          form.reset();
          labelList.innerHTML = "";
          labelList.appendChild(createLabelInput());
        } else {
          Swal.fire({
            icon: "error",
            title: "Save Failed",
            text: "Something went wrong while saving the template.",
          });
        }
      })
      .catch((err) => {
        console.error("Error:", err);
        Swal.fire({
          icon: "error",
          title: "Network Error",
          text: "An error occurred while saving. Please try again.",
        });
      });
  });
  const machineTypeSelect = document.getElementById("machineType");

  fetch("/get-machine-types/")
    .then((response) => response.json())
    .then((data) => {
      if (data.status === "success") {
        data.machine_names.forEach((type) => {
          const option = document.createElement("option");
          option.value = type; // saved value
          option.textContent = type; // shown text
          machineTypeSelect.appendChild(option);
        });
      }
    })
    .catch((err) => {
      console.error("Machine type fetch error:", err);
    });
});
