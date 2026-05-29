function styleAddButton(btn) {
  btn.style.backgroundColor = "#bde268";
  btn.style.borderColor = "#bde268";
  btn.style.color = "#000";
}

function showDialog(options) {
  if (typeof Swal !== "undefined") {
    return Swal.fire(options);
  }

  const title = options.title
    ? options.title + (options.text ? "\n" + options.text : "")
    : options.text || "";

  if (options.showCancelButton) {
    const confirmed = window.confirm(title || "Confirm?");
    return Promise.resolve({ isConfirmed: confirmed, value: confirmed });
  }

  alert(title || "Notice");
  return Promise.resolve({ isConfirmed: true, value: true });
}

function showLoadingState() {
  if (typeof Swal !== "undefined") {
    Swal.fire({
      title: "Saving Machine",
      text: "Uploading documents and saving details. This may take up to 10 seconds.",
      allowOutsideClick: false,
      allowEscapeKey: false,
      didOpen: () => {
        Swal.showLoading();
      },
    });
  } else {
    console.log("Saving machine... (SweetAlert unavailable)");
  }
}

function closeLoadingState() {
  if (typeof Swal !== "undefined") {
    Swal.close();
  }
}

function resetSubmitButton() {
  const submitBtn = document.getElementById("submitBtn");
  if (submitBtn) {
    submitBtn.disabled = false;
    submitBtn.innerText = "Submit & Generate QR";
  }
}

document.addEventListener("DOMContentLoaded", function () {
  document.querySelectorAll(".addRow").forEach(styleAddButton);
});

document.addEventListener("DOMContentLoaded", function () {
  const nextBtn = document.getElementById("nextStepBtn");
  const backBtn = document.getElementById("backStepBtn");

  if (nextBtn) {
    nextBtn.addEventListener("click", function () {
      const step1 = document.getElementById("step1");
      const step2 = document.getElementById("step2");
      if (step1 && step2) {
        step1.classList.add("d-none");
        step2.classList.remove("d-none");
      }
    });
  }

  if (backBtn) {
    backBtn.addEventListener("click", function () {
      const step1 = document.getElementById("step1");
      const step2 = document.getElementById("step2");
      if (step1 && step2) {
        step2.classList.add("d-none");
        step1.classList.remove("d-none");
      }
    });
  }
});

document.addEventListener("click", function (e) {
  /* ---------- ADD ROW ---------- */
  if (e.target.classList.contains("addRow")) {
    const wrapper = document.getElementById("keyValueWrapper");
    const firstSelect = wrapper.querySelector('select[name="key[]"]');
    const selectHTML = firstSelect.innerHTML;

    // Hide + button on all rows
    wrapper.querySelectorAll(".addRow").forEach((btn) => {
      btn.style.display = "none";
    });

    let row = `
    <div class="row mb-2 key-row">
        <div class="col-md-5">
            <select name="key[]" class="form-select slim-key" required>
                ${selectHTML}
            </select>
        </div>

        <div class="col-md-5">
            <textarea name="value[]" class="form-control" placeholder="Enter value" rows="1" required></textarea>
        </div>

        <div class="col-md-2 d-flex gap-1">
            <button type="button"
                    class="btn btn-sm addRow fw-bold">+</button>
            <button type="button"
                    class="btn btn-danger btn-sm removeRow">−</button>
        </div>
    </div>`;

    wrapper.insertAdjacentHTML("beforeend", row);
    const newRow = wrapper.querySelector(".key-row:last-child");
    initSlimSelect(newRow);
    const newAddBtn = wrapper.querySelector(".key-row:last-child .addRow");
    styleAddButton(newAddBtn);
  }

  if (e.target.classList.contains("removeRow")) {
    const wrapper = document.getElementById("keyValueWrapper");
    const rows = wrapper.querySelectorAll(".key-row");

    if (rows.length === 1) {
      showDialog({
        icon: "warning",
        title: "Action not allowed",
        text: "At least one machine detail row is required.",
        confirmButtonColor: "#bde268",
      });
      return;
    }

    e.target.closest(".key-row").remove();
    updateSlimSelectOptions();
    const remainingRows = wrapper.querySelectorAll(".key-row");
    const lastAddBtn =
      remainingRows[remainingRows.length - 1].querySelector(".addRow");

    lastAddBtn.style.display = "inline-block";
    styleAddButton(lastAddBtn);
  }
});

window.uploadedFiles = {};

document.addEventListener("click", function (e) {
  if (e.target.classList.contains("doc-upload-btn")) {
    const key = e.target.dataset.key;
    document.getElementById(`file_${key}`).click();
  }
});

document.addEventListener("change", function (e) {
  if (e.target.type === "file" && e.target.id.startsWith("file_")) {
    const key = e.target.id.replace("file_", "");
    const files = e.target.files;

    if (!uploadedFiles[key]) {
      uploadedFiles[key] = [];
    }

    for (let i = 0; i < files.length; i++) {
      uploadedFiles[key].push(files[i]);
    }

    renderFileList(key);

    e.target.value = "";
  }
});

function renderFileList(key) {
  const list = document.getElementById(`list_${key}`);
  list.innerHTML = "";

  uploadedFiles[key].forEach((file, index) => {
    const li = document.createElement("li");
    li.classList.add("d-flex", "align-items-center", "gap-2");

    // 🔹 Bullet + file name
    const nameSpan = document.createElement("span");
    nameSpan.innerHTML = "&bull; " + file.name;
    nameSpan.style.flex = "1";

    /* Preview button */
    const previewBtn = document.createElement("button");
    previewBtn.type = "button";
    previewBtn.className = "btn btn-sm";
    previewBtn.style.padding = "2px 6px";

    /* 👁 icon wrapped in span */
    previewBtn.innerHTML = `<span class="preview-eye">👁</span>`;

    /* Style ONLY the icon (not the button) */
    const eyeSpan = previewBtn.querySelector(".preview-eye");
    eyeSpan.style.fontSize = "18px";
    eyeSpan.style.lineHeight = "1";

    /* Click action */
    previewBtn.onclick = () => {
      const url = URL.createObjectURL(file);
      window.open(url, "_blank");
    };

    // Remove button
    const removeBtn = document.createElement("button");
    removeBtn.type = "button";
    removeBtn.className = "btn btn-sm btn-danger";
    removeBtn.textContent = "✖";

    removeBtn.onclick = () => {
      uploadedFiles[key].splice(index, 1);
      renderFileList(key);
    };

    li.appendChild(nameSpan);
    li.appendChild(previewBtn);
    li.appendChild(removeBtn);

    list.appendChild(li);
  });
}

let slimInstances = [];

function initSlimSelect(context = document) {
  context.querySelectorAll(".slim-key").forEach((select) => {
    if (!select.slim) {
      const slim = new SlimSelect({
        select: select,
        placeholder: "Select Field",
        allowDeselect: true,
        deselectLabel: "<span>✖</span>",
        onChange: () => {
          updateSlimSelectOptions();
        },
      });

      slimInstances.push(slim);
    }
  });

  updateSlimSelectOptions();
}

document.addEventListener("DOMContentLoaded", function () {
  initSlimSelect();
});

function updateSlimSelectOptions() {
  // Collect all selected values
  const selectedValues = Array.from(document.querySelectorAll(".slim-key"))
    .map((select) => select.value)
    .filter((val) => val !== "");

  slimInstances.forEach((instance) => {
    const selectEl = instance.select.select;
    const currentValue = selectEl.value; // 🔥 preserve current selection

    const data = Array.from(selectEl.options).map((opt) => ({
      text: opt.text,
      value: opt.value,
      disabled:
        selectedValues.includes(opt.value) && opt.value !== currentValue, // keep current value enabled
    }));

    instance.setData(data);

    // 🔥 Restore selected value
    if (currentValue) {
      instance.setSelected(currentValue);
    }
  });
}

document.addEventListener("DOMContentLoaded", function () {
  if (window.uploadedFiles) {
    window.uploadedFiles = {};
  }

  const redirectUrlEl = document.getElementById("redirectUrl");
  const checkUrl = redirectUrlEl?.dataset.checkMachineUniqueIdUrl || "";
  const successRedirectUrl = redirectUrlEl?.value || "";
  const duplicateError = redirectUrlEl?.dataset.duplicateError === "true";
  const errorMessage = redirectUrlEl?.dataset.errorMessage || null;
  const messages = Array.from(document.querySelectorAll(".message-data")).map(
    (el) => ({
      tags: el.dataset.tags,
      text: el.value,
    }),
  );

  const form = document.getElementById("machineForm");
  const select = document.getElementById("machine_select");
  const manual = document.getElementById("machine_manual");
  const nextBtn = document.getElementById("nextStepBtn");

  const slim = new SlimSelect({
    select: "#machine_select",
    placeholder: "Select Equipment",
  });

  function getSelectValue() {
    return slim.getSelected()[0] || "";
  }

  function validateEquipment() {
    const selectVal = getSelectValue();
    const manualVal = manual.value.trim();

    if (selectVal && manualVal) {
      showDialog({
        icon: "warning",
        title: "Invalid Input",
        text: "Please select equipment from SAP OR enter manually, not both.",
      });

      slim.set("");
      manual.value = "";
      return false;
    }
    return true;
  }

  if (select) {
    select.addEventListener("change", function () {
      if (getSelectValue()) {
        manual.value = "";
      }
    });
  }

  if (manual) {
    manual.addEventListener("input", function () {
      if (manual.value.trim() !== "" && getSelectValue()) {
        showDialog({
          icon: "warning",
          title: "Invalid Input",
          text: "Please use either SAP equipment OR manual entry.",
        });
        manual.value = "";
      }
    });

    let checkTimeout;
    manual.addEventListener("input", function () {
      clearTimeout(checkTimeout);
      const value = this.value.trim();
      if (value === "" || !checkUrl) return;

      checkTimeout = setTimeout(function () {
        fetch(`${checkUrl}?machine_id=${encodeURIComponent(value)}`)
          .then((response) => response.json())
          .then((data) => {
            if (data.exists) {
              showDialog({
                icon: "warning",
                title: "Duplicate Machine ID",
                text: "Machine with this unique ID already exists.",
                timer: 900,
                showConfirmButton: false,
              });
            }
          })
          .catch((error) => console.error("Error:", error));
      }, 2000);
    });
  }

  if (nextBtn) {
    nextBtn.addEventListener("click", function () {
      const selectVal = getSelectValue();
      const manualVal = manual.value.trim();

      if (!selectVal && !manualVal) {
        showDialog({
          icon: "error",
          title: "Equipment Required",
          text: "Select equipment from SAP or enter manually.",
        });
        return;
      }

      if (!validateEquipment()) return;

      document.getElementById("step1").style.display = "none";
      document.getElementById("step2").style.display = "block";
    });
  }

  if (form) {
    form.addEventListener("submit", function (e) {
      const selectVal = getSelectValue();
      const manualVal = manual.value.trim();

      if (!selectVal && !manualVal) {
        e.preventDefault();
        showDialog({
          icon: "error",
          title: "Equipment Required",
          text: "Select equipment from SAP or enter manually.",
        });
        return;
      }

      if (!validateEquipment()) {
        e.preventDefault();
        return;
      }

      e.preventDefault();
      showDialog({
        title: "Confirm Save",
        text: "Are you sure you want to save this machine?",
        icon: "question",
        showCancelButton: true,
        confirmButtonText: "Yes, Save",
        cancelButtonText: "Cancel",
        confirmButtonColor: "#28a745",
        cancelButtonColor: "#6c757d",
      }).then((result) => {
        if (result.isConfirmed) {
          const submitBtn = document.getElementById("submitBtn");
          if (submitBtn) {
            submitBtn.disabled = true;
            submitBtn.innerText = "Submitting...";
          }

          showLoadingState();

          const formData = new FormData(form);
          if (window.uploadedFiles) {
            Object.entries(window.uploadedFiles).forEach(([key, files]) => {
              files.forEach((file) => {
                formData.append(key, file);
              });
            });
          }

          const controller = new AbortController();
          const requestTimeout = setTimeout(() => controller.abort(), 120000);

          fetch(form.action || window.location.href, {
            method: "POST",
            body: formData,
            credentials: "same-origin",
            headers: {
              "X-Requested-With": "XMLHttpRequest",
            },
            signal: controller.signal,
          })
            .then(async (response) => {
              clearTimeout(requestTimeout);
              const contentType = response.headers.get("content-type") || "";

              if (contentType.includes("application/json")) {
                const data = await response.json();
                closeLoadingState();

                if (data.ok) {
                  showDialog({
                    icon: "success",
                    title: "Saved Successfully",
                    text: data.message || "Machine master has been created.",
                    timer: 2500,
                    showConfirmButton: false,
                  }).then(() => {
                    window.location.href =
                      data.redirect_url || successRedirectUrl || response.url;
                  });
                  return;
                }

                resetSubmitButton();
                if (data.reload_url) {
                  window.location.href = data.reload_url;
                  return;
                }
                showDialog({
                  icon: "error",
                  title: "Save Failed",
                  text:
                    data.message ||
                    "Unable to save the machine. Please try again.",
                });
                return;
              }

              if (response.redirected) {
                closeLoadingState();
                window.location.href = response.url;
                return;
              }

              const html = await response.text();
              closeLoadingState();
              if (html) {
                document.open();
                document.write(html);
                document.close();
              }
            })
            .catch((error) => {
              clearTimeout(requestTimeout);
              closeLoadingState();
              resetSubmitButton();
              console.error("Submit error:", error);
              const isAbort = error && error.name === "AbortError";
              showDialog({
                icon: "error",
                title: "Submission Failed",
                text: isAbort
                  ? "Request timed out. Please check the machine list or try again."
                  : "Unable to save the machine. Please try again.",
              });
            });
        }
      });
    });
  }

  if (duplicateError) {
    showDialog({
      icon: "error",
      title: "Duplicate Machine ID",
      text: "Machine with this unique ID already exists.",
    });
  }

  if (errorMessage) {
    showDialog({
      icon: "error",
      title: "Save Failed",
      text: errorMessage,
      confirmButtonText: "OK",
    });
  }

  messages.forEach((message) => {
    showDialog({
      icon: message.tags === "success" ? "success" : "error",
      title: message.tags === "success" ? "Success" : "Error",
      text: message.text,
      timer: message.tags === "success" ? 2000 : undefined,
      showConfirmButton: message.tags !== "success",
    });
  });
});

document.addEventListener("DOMContentLoaded", function () {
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
