document.addEventListener("DOMContentLoaded", function () {
  const nowDate = new Date();
  const form = document.getElementById("assetForm");
  const toolMasterForm = document.getElementById("toolMasterForm");
  const toolIdInput = document.getElementById("tool_id");
  const toolNameInput = document.getElementById("tool_name");
  const toolSaveBtn = document.getElementById("toolSaveBtn");
  const serviceRequestSaveBtn = document.getElementById(
    "serviceRequestSaveBtn",
  );
  const machineIdSelect = document.getElementById("machine_id");
  const machineNameInput = document.getElementById("machine_name");
  const toolMasterUrls = document.getElementById("toolMasterUrls");
  const saveToolMasterUrl = toolMasterUrls?.dataset.saveUrl || "";
  const listToolMasterUrl = toolMasterUrls?.dataset.listUrl || "";
  let toolMasterDataTable = null;

  function resetToolForm() {
    if (toolMasterForm) {
      toolMasterForm.reset();
    }
    if (toolIdInput) {
      toolIdInput.value = "";
    }
    if (toolSaveBtn) {
      toolSaveBtn.textContent = "Save";
    }
  }

  document
    .querySelectorAll("#serviceRequestMessages .message-item")
    .forEach((messageEl) => {
      const tags = (messageEl.dataset.tags || "").toLowerCase();
      const icon = tags.includes("success")
        ? "success"
        : tags.includes("warning")
          ? "warning"
          : "error";
      showDialog({
        icon: icon,
        title: icon === "success" ? "Saved" : "Notice",
        text: messageEl.dataset.text || "",
        timer: icon === "success" ? 1800 : undefined,
        showConfirmButton: icon !== "success",
      });
    });

  function formatDateTimeForDisplay(dateObj) {
    const year = dateObj.getFullYear();
    const month = String(dateObj.getMonth() + 1).padStart(2, "0");
    const day = String(dateObj.getDate()).padStart(2, "0");
    const hours = String(dateObj.getHours()).padStart(2, "0");
    const minutes = String(dateObj.getMinutes()).padStart(2, "0");
    return `${year}-${month}-${day} ${hours}:${minutes}`;
  }

  // Flatpickr initialization
  flatpickr("#error_date", {
    enableTime: true,
    dateFormat: "Y-m-d H:i",
    allowInput: true,
  });

  const requestedDateInput = document.getElementById("requested_date");
  if (requestedDateInput && !requestedDateInput.value) {
    requestedDateInput.value = formatDateTimeForDisplay(nowDate);
  }

  if (document.getElementById("schedule_date")) {
    flatpickr("#schedule_date", {
      enableTime: true,
      dateFormat: "Y-m-d H:i",
      allowInput: true,
    });
  }

  // Prevent accidental Enter key submission (non-textarea)
  form.addEventListener("keydown", function (event) {
    if (event.key === "Enter" && event.target.tagName !== "TEXTAREA") {
      event.preventDefault();
    }
  });

  function readCsrfToken() {
    return (
      document.querySelector("#assetForm [name=csrfmiddlewaretoken]")?.value ||
      ""
    );
  }

  function loadToolMasterRows() {
    if (!listToolMasterUrl) return;
    fetch(listToolMasterUrl, { credentials: "same-origin" })
      .then((res) => res.json())
      .then((data) => {
        if (!data.ok) {
          throw new Error(data.message || "Failed to load tool master list");
        }
        const rows = data.rows || [];
        if (window.$ && $.fn.DataTable) {
          if (!toolMasterDataTable) {
            toolMasterDataTable = $("#toolMasterTable").DataTable({
              data: rows,
              destroy: true,
              columns: [
                {
                  data: null,
                  render: (_data, _type, _row, meta) => meta.row + 1,
                },
                { data: "tool_name" },
                {
                  data: null,
                  orderable: false,
                  searchable: false,
                  render: (row) =>
                    `<button type="button" class="btn btn-sm btn-primary tool-edit-btn" data-id="${row.id}" data-name="${row.tool_name || ""}">Edit</button>`,
                },
              ],
            });
          } else {
            toolMasterDataTable.clear();
            toolMasterDataTable.rows.add(rows);
            toolMasterDataTable.draw();
          }
        } else {
          const tbody = document.querySelector("#toolMasterTable tbody");
          if (!tbody) return;
          tbody.innerHTML = rows
            .map(
              (row, index) => `
            <tr>
              <td>${index + 1}</td>
              <td>${row.tool_name || "-"}</td>
              <td><button type="button" class="btn btn-sm btn-primary tool-edit-btn" data-id="${row.id}" data-name="${row.tool_name || ""}">Edit</button></td>
            </tr>`,
            )
            .join("");
        }
      })
      .catch((err) => {
        showDialog({
          icon: "error",
          title: "Tool Master",
          text: err.message || "Unable to load tool master list.",
        });
      });
  }

  if (toolMasterForm) {
    toolMasterForm.addEventListener("submit", function (event) {
      event.preventDefault();
      if (!saveToolMasterUrl) return;

      const formData = new FormData();
      formData.append("tool_id", (toolIdInput?.value || "").trim());
      formData.append("tool_name", (toolNameInput?.value || "").trim());

      fetch(saveToolMasterUrl, {
        method: "POST",
        body: formData,
        credentials: "same-origin",
        headers: { "X-CSRFToken": readCsrfToken() },
      })
        .then((res) => res.json())
        .then((data) => {
          if (!data.ok) {
            throw new Error(data.message || "Failed to save tool master");
          }
          showDialog({
            icon: "success",
            title: "Saved",
            text: data.message || "Tool master saved successfully.",
            timer: 1400,
            showConfirmButton: false,
          });
          resetToolForm();
          loadToolMasterRows();
        })
        .catch((err) => {
          showDialog({
            icon: "error",
            title: "Save Failed",
            text: err.message || "Unable to save tool master.",
          });
        });
    });
  }

  const toolMasterModal = document.getElementById("toolMasterModal");
  if (toolMasterModal) {
    toolMasterModal.addEventListener("shown.bs.modal", function () {
      loadToolMasterRows();
      if (toolNameInput) toolNameInput.focus();
    });
  }

  document.addEventListener("click", function (event) {
    const btn = event.target.closest(".tool-edit-btn");
    if (!btn) {
      return;
    }
    const toolId = btn.getAttribute("data-id") || "";
    const toolName = btn.getAttribute("data-name") || "";
    if (toolIdInput) {
      toolIdInput.value = toolId;
    }
    if (toolNameInput) {
      toolNameInput.value = toolName;
      toolNameInput.focus();
    }
    if (toolSaveBtn) {
      toolSaveBtn.textContent = "Update";
    }
  });

  function syncMachineNameFromSelectedId() {
    if (!machineIdSelect || !machineNameInput) return;
    const selectedOption =
      machineIdSelect.options[machineIdSelect.selectedIndex];
    const machineName = selectedOption?.dataset?.machineName || "";
    machineNameInput.value = machineName;
  }

  if (machineIdSelect) {
    machineIdSelect.addEventListener("change", syncMachineNameFromSelectedId);
    syncMachineNameFromSelectedId();
  }

  // Submit button confirmation + validation
  if (serviceRequestSaveBtn) {
    serviceRequestSaveBtn.addEventListener("click", function (e) {
      e.preventDefault();

      if (!form.checkValidity()) {
        form.reportValidity();
        return;
      }

      const errorDateStr = document.getElementById("error_date").value;
      const requestDateStr = document.getElementById("requested_date").value;
      const scheduleDateStr =
        document.getElementById("schedule_date")?.value || "";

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
  }
});
