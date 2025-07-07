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

    const input = document.createElement("input");
    input.type = "text";
    input.className = "form-control me-2";
    input.name = "labels[]";
    input.placeholder = "Checklist Label";

    const fileInput = document.createElement("input");
    fileInput.type = "file";
    fileInput.className = "form-control me-2";
    fileInput.name = "images[]";

    const removeBtn = document.createElement("button");
    removeBtn.type = "button";
    removeBtn.className = "btn btn-danger btn-sm remove-btn";
    removeBtn.textContent = "×";

    container.appendChild(input);
    container.appendChild(fileInput);
    container.appendChild(removeBtn);

    return container;
  }

  // Add the first input group when the page loads
  labelList.appendChild(createLabelInput());

  // Handle + Add Label button
  addLabelBtn.addEventListener("click", function () {
    labelList.appendChild(createLabelInput());
  });

  // Handle remove button (event delegation)
  labelList.addEventListener("click", function (e) {
    if (e.target && e.target.classList.contains("remove-btn")) {
      e.target.closest(".label-input-group").remove();
    }
  });

  // Handle form submission
  form.addEventListener("submit", function (e) {
    e.preventDefault();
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
          alert("Template saved!");
          form.reset();
          labelList.innerHTML = "";
          labelList.appendChild(createLabelInput());
        } else {
          alert("Failed to save template.");
        }
      })
      .catch((err) => {
        console.error("Error:", err);
        alert("An error occurred while saving.");
      });
  });
});
