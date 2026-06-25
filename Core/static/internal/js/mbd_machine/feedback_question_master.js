function getCSRFToken() {
  return document.querySelector("[name=csrfmiddlewaretoken]").value;
}

function getConfig() {
  return document.getElementById("feedbackMasterConfig");
}

function buildActionUrl(baseUrl, id) {
  return baseUrl.replace("/0/", `/${id}/`);
}

function toggleOptionsField() {
  const typeEl = document.getElementById("questionType");
  const optionsGroup = document.getElementById("optionsGroup");
  if (!typeEl || !optionsGroup) {
    return;
  }
  const needsOptions = ["multi_select", "radio", "checkbox"].includes(
    typeEl.value,
  );
  optionsGroup.classList.toggle("is-hidden", !needsOptions);
}

document.addEventListener("DOMContentLoaded", function () {
  const config = getConfig();
  const editBase = config ? config.dataset.editUrlBase : "";
  const deleteBase = config ? config.dataset.deleteUrlBase : "";

  if (typeof $ !== "undefined" && $("#feedbackQuestionTable").length) {
    $("#feedbackQuestionTable").DataTable();
  }

  const typeEl = document.getElementById("questionType");
  if (typeEl) {
    typeEl.addEventListener("change", function () {
      toggleOptionsField();

      const needsOptions = ["multi_select", "radio", "checkbox"].includes(
        this.value,
      );

      if (needsOptions && optionContainer.children.length === 0) {
        addOption();
      }

      if (!needsOptions) {
        optionContainer.innerHTML = "";
        hiddenOptions.value = "";
      }
    });

    toggleOptionsField();
  }

  const form = document.getElementById("feedbackQuestionForm");
  if (form) {
    form.addEventListener("submit", function (event) {
      event.preventDefault();
      if (typeof Swal === "undefined") {
        form.submit();
        return;
      }
      Swal.fire({
        title: "Save question?",
        icon: "question",
        showCancelButton: true,
        confirmButtonText: "Save",
      }).then((result) => {
        if (result.isConfirmed) {
          form.submit();
        }
      });
    });
  }

  document.querySelectorAll(".edit-question-btn").forEach((button) => {
    button.addEventListener("click", function () {
      const row = button.closest("tr");
      if (!row || typeof Swal === "undefined") {
        return;
      }

      const id = row.dataset.id;
      const oldText = row.dataset.text || "";
      const oldType = row.dataset.type || "";
      const oldOptions = (row.dataset.options || "").split("|||").join("\n");
      const oldOrder = row.dataset.order || "0";
      const oldRequired = row.dataset.required === "1";

      Swal.fire({
        title: "Edit Feedback Question",
        html:
          '<textarea id="swalQuestionText" class="form-control mb-2" rows="2"></textarea>' +
          '<select id="swalQuestionType" class="form-select mb-2">' +
          '<option value="short_answer">Short Answer</option>' +
          '<option value="multi_select">Multi Select</option>' +
          '<option value="radio">Radio</option>' +
          '<option value="checkbox">Checkbox</option>' +
          '<option value="star_rating">Star Rating</option>' +
          '<option value="paragraph">Paragraph</option>' +
          "</select>" +
          '<textarea id="swalQuestionOptions" class="form-control mb-2" rows="3" placeholder="One option per line"></textarea>' +
          '<input id="swalQuestionOrder" type="number" class="form-control mb-2" min="0" />' +
          '<label><input id="swalQuestionRequired" type="checkbox" /> Required</label>',
        focusConfirm: false,
        showCancelButton: true,
        confirmButtonText: "Update",
        didOpen: () => {
          document.getElementById("swalQuestionText").value = oldText;
          document.getElementById("swalQuestionType").value = oldType;
          document.getElementById("swalQuestionOptions").value = oldOptions;
          document.getElementById("swalQuestionOrder").value = oldOrder;
          document.getElementById("swalQuestionRequired").checked = oldRequired;
        },
        preConfirm: () => {
          return {
            question_text: document
              .getElementById("swalQuestionText")
              .value.trim(),
            question_type: document.getElementById("swalQuestionType").value,
            options: document.getElementById("swalQuestionOptions").value,
            display_order: document.getElementById("swalQuestionOrder").value,
            is_required: document.getElementById("swalQuestionRequired").checked
              ? "on"
              : "",
          };
        },
      }).then((result) => {
        if (
          !result.isConfirmed ||
          !result.value ||
          !result.value.question_text
        ) {
          return;
        }

        const body = new URLSearchParams({
          question_text: result.value.question_text,
          question_type: result.value.question_type,
          options: result.value.options,
          display_order: result.value.display_order || "0",
          is_required: result.value.is_required,
          csrfmiddlewaretoken: getCSRFToken(),
        });

        fetch(buildActionUrl(editBase, id), {
          method: "POST",
          headers: { "X-Requested-With": "XMLHttpRequest" },
          body: body,
          credentials: "same-origin",
        }).then(() => {
          window.location.reload();
        });
      });
    });
  });

  document.querySelectorAll(".delete-question-btn").forEach((button) => {
    button.addEventListener("click", function () {
      const row = button.closest("tr");
      if (!row || typeof Swal === "undefined") {
        return;
      }
      const id = row.dataset.id;

      Swal.fire({
        title: "Delete question?",
        icon: "warning",
        showCancelButton: true,
        confirmButtonText: "Delete",
      }).then((result) => {
        if (!result.isConfirmed) {
          return;
        }
        const body = new URLSearchParams({
          csrfmiddlewaretoken: getCSRFToken(),
        });
        fetch(buildActionUrl(deleteBase, id), {
          method: "POST",
          headers: { "X-Requested-With": "XMLHttpRequest" },
          body: body,
          credentials: "same-origin",
        }).then(() => {
          window.location.reload();
        });
      });
    });
  });
  const optionContainer = document.getElementById("optionContainer");
  const hiddenOptions = document.getElementById("optionsInput");

  function updateHiddenOptions() {
    const values = [];

    optionContainer.querySelectorAll(".option-input").forEach((input) => {
      if (input.value.trim()) {
        values.push(input.value.trim());
      }
    });

    hiddenOptions.value = values.join("\n");
  }

  function addOption(value = "") {
    const count = optionContainer.querySelectorAll(".option-row").length + 1;

    const row = document.createElement("div");
    row.className = "option-row d-flex align-items-center gap-2 mb-2";

    row.innerHTML = `
        <span style="width:80px;">Option ${count}</span>

        <input
            type="text"
            class="form-control option-input"
            value="${value}"
            placeholder="Enter Option ${count}">

        <button
            type="button"
            class="btn btn-success btn-sm add-option">
            +
        </button>

        <button
            type="button"
            class="btn btn-danger btn-sm remove-option">
            ×
        </button>
    `;

    optionContainer.appendChild(row);

    row
      .querySelector(".option-input")
      .addEventListener("input", updateHiddenOptions);

    row.querySelector(".add-option").addEventListener("click", function () {
      addOption();
    });

    row.querySelector(".remove-option").addEventListener("click", function () {
      row.remove();
      renumberOptions();
      updateHiddenOptions();
    });

    updateHiddenOptions();
  }
  const addBtn = document.getElementById("addOptionBtn");

  if (addBtn) {
    addBtn.addEventListener("click", function () {
      addOption();
    });
  }
  function renumberOptions() {
    optionContainer.querySelectorAll(".option-row").forEach((row, index) => {
      row.querySelector("span").textContent = `Option ${index + 1}`;

      row.querySelector("input").placeholder = `Enter Option ${index + 1}`;
    });
  }
  document
    .getElementById("addOptionBtn")
    .addEventListener("click", function () {
      addOption();
    });
});
