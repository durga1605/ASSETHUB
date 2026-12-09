function showMetallurgyFlashMessages() {
  const container = document.getElementById("metallurgy-flash-messages");
  if (!container || typeof Swal === "undefined") return;

  container.querySelectorAll(".message-item").forEach((messageEl) => {
    const tags = (messageEl.dataset.icon || "success").toLowerCase();
    let icon = "success";
    if (tags.includes("error")) icon = "error";
    else if (tags.includes("warning")) icon = "warning";

    Swal.fire({
      icon,
      title: messageEl.dataset.title || "Done",
      timer: 2400,
      showConfirmButton: false,
      toast: true,
      position: "top-end",
    });
  });
}

function getCookie(name) {
  let cookieValue = null;
  if (document.cookie && document.cookie !== "") {
    const cookies = document.cookie.split(";");
    for (let i = 0; i < cookies.length; i++) {
      const cookie = cookies[i].trim();
      if (cookie.substring(0, name.length + 1) === name + "=") {
        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
        break;
      }
    }
  }
  return cookieValue;
}

const csrftoken = getCookie("csrftoken");

document.addEventListener("DOMContentLoaded", function () {
  const inputs = [
    { inputId: "micro_case", previewId: "preview_case" },
    { inputId: "micro_core", previewId: "preview_core" },
    { inputId: "micro_scale", previewId: "preview_scale" },
    { inputId: "micro_nmtp", previewId: "preview_nmtp" },
  ];

  inputs.forEach(({ inputId, previewId }) => {
    const input = document.getElementById(inputId);
    const preview = document.getElementById(previewId);
    if (!input || !preview) return;

    input.addEventListener("change", function () {
      const file = this.files[0];
      if (file) {
        const reader = new FileReader();
        reader.onload = function (e) {
          preview.src = e.target.result;
          preview.style.display = "block";
          preview.classList.add("visible", "has-image");
        };
        reader.readAsDataURL(file);
      }
    });

    preview.addEventListener("click", function () {
      const modalImg = document.getElementById("modalImage");
      if (!modalImg) return;
      modalImg.src = this.src;
      const modal = new bootstrap.Modal(document.getElementById("imageModal"));
      modal.show();
    });
  });
});

function removeFile(inputId, previewId) {
  const input = document.getElementById(inputId);
  const preview = document.getElementById(previewId);
  if (input) input.value = "";
  if (preview) {
    preview.src = "";
    preview.style.display = "none";
    preview.classList.remove("visible", "has-image");
  }
}

document.addEventListener("DOMContentLoaded", function () {
  const removeCase = document.getElementById("remove_case");
  const removeCore = document.getElementById("remove_core");
  const removeScale = document.getElementById("remove_scale");
  const removenmtp = document.getElementById("remove_nmtp");

  if (removeCase)
    removeCase.addEventListener("click", () =>
      removeFile("micro_case", "preview_case"),
    );
  if (removeCore)
    removeCore.addEventListener("click", () =>
      removeFile("micro_core", "preview_core"),
    );
  if (removeScale)
    removeScale.addEventListener("click", () =>
      removeFile("micro_scale", "preview_scale"),
    );
  if (removenmtp)
    removenmtp.addEventListener("click", () =>
      removeFile("micro_nmtp", "preview_nmtp"),
    );
});

function previewImage(input, previewId) {
  const file = input.files[0];
  const preview = document.getElementById(previewId);
  if (file && preview) {
    const reader = new FileReader();
    reader.onload = function (e) {
      preview.src = e.target.result;
      preview.style.display = "block";
      preview.classList.add("visible", "has-image");
    };
    reader.readAsDataURL(file);
  } else if (preview) {
    preview.style.display = "none";
    preview.classList.remove("visible", "has-image");
  }
}

document.addEventListener("DOMContentLoaded", function () {
  const partDrawing = document.getElementById("partDrawingImage");
  if (partDrawing && partDrawing.src) {
    partDrawing.classList.add("has-image");
    partDrawing.addEventListener("click", function () {
      const modalImg = document.getElementById("modalImage");
      const modalEl = document.getElementById("imageModal");
      if (!modalImg || !modalEl) return;
      modalImg.src = this.src;
      bootstrap.Modal.getOrCreateInstance(modalEl).show();
    });
  }
});

document.getElementById("micro_case")?.addEventListener("change", function () {
  previewImage(this, "preview_case");
});
document.getElementById("micro_core")?.addEventListener("change", function () {
  previewImage(this, "preview_core");
});
document.getElementById("micro_scale")?.addEventListener("change", function () {
  previewImage(this, "preview_scale");
});
document.getElementById("micro_nmtp")?.addEventListener("change", function () {
  previewImage(this, "preview_nmtp");
});

function attachListeners() {
  if (attachListeners._attached) return;
  attachListeners._attached = true;

  document.addEventListener("input", function (e) {
    if (
      e.target &&
      (e.target.id === "cutOffInput" || e.target.matches(".pcd-input"))
    ) {
      updateEffectiveCaseDepth();
      generateGraph();
      highlightObservations();
    }

    if (e.target && e.target.matches(".dynamic-pcd-header")) {
      syncSummaryEcdTable();
      generateGraph();
    }

    if (e.target && e.target.matches(".dynamic-spec-ecd")) {
      const firstDynamicSpec = document.querySelector(".dynamic-spec-ecd");
      const masterSpec = document.getElementById("spec_casedepth_scale_master");
      if (firstDynamicSpec && masterSpec) {
        masterSpec.value = firstDynamicSpec.value;
      }
      highlightObservations();
    }
  });
}

document.addEventListener("input", function (e) {
  if (e.target && /^s\d+$/.test(e.target.name)) {
    updateSummaryValues();
  }
  if (e.target && /^r\d+$/.test(e.target.name)) {
    updateSummaryValues();
  }
});

function getHardnessStack(type) {
  return document.getElementById(
    type === "surface" ? "surfaceHardnessStack" : "coreHardnessStack",
  );
}

function getDepthPcdRows() {
  return Array.from(document.querySelectorAll("#depthPcdStack .depth-pcd-row"));
}

function syncHardnessButtons() {
  const grid = document.querySelector(".observation-grid");
  if (!grid) return;

  grid.querySelectorAll(".add-hardness-btn").forEach((btn) => {
    btn.style.display = "";
  });
}

function getNextHardnessIndex(type) {
  const stack = getHardnessStack(type);
  if (!stack) return 1;

  const valuePrefix = type === "surface" ? "s" : "r";
  const labelPrefix = type === "surface" ? "surface_label_" : "core_label_";

  const inputs = Array.from(
    stack.querySelectorAll(
      `input[name^="${labelPrefix}"], input[name^="${valuePrefix}"]`,
    ),
  );

  const indexes = inputs.map((input) => {
    const match = input.name.match(
      new RegExp(`(?:${labelPrefix}|${valuePrefix})(\\d+)$`),
    );
    return match ? parseInt(match[1], 10) : 0;
  });
  return Math.max(0, ...indexes) + 1;
}

function createHardnessRowItem(type, opts = {}) {
  const isSurface = type === "surface";
  const labelChar = isSurface ? "S" : "R";
  const labelClass = isSurface ? "surface-label-cell" : "core-label-cell";
  let idx = opts.index;
  if (idx === undefined || idx === null) {
    if (opts.name) {
      const match = String(opts.name).match(/^(?:s|r)(\d+)$/i);
      idx = match ? parseInt(match[1], 10) : getNextHardnessIndex(type);
    } else {
      idx = getNextHardnessIndex(type);
    }
  }

  const inputName = opts.name || `${labelChar.toLowerCase()}${idx}`;
  const newLabel = opts.label || `${labelChar}${idx}`;
  const inputValue = opts.value ?? "";

  const item = document.createElement("div");
  item.classList.add("hardness-row-item", "dynamic-hardness-row");
  item.dataset.hardnessType = type;
  item.innerHTML = `
    <div class="${labelClass}">
      <div class="section-label-with-remove">
        <input type="text"
       class="hardness-label-input"
       name="${type}_label_${idx}"
       value="${newLabel}">
        <button type="button"
                class="btn btn-sm btn-danger btn-smaller remove-hardness-row"
                title="Remove row">x</button>
      </div>
    </div>
    <div class="hardness-value-cell">
      <input type="text"
             autocomplete="off"
             class="hardness-input"
             name="${inputName}"
             id="${inputName}"
             value="${inputValue}">
    </div>
  `;
  return item;
}

function addHardnessRow(type, opts = {}) {
  const stack = getHardnessStack(type);
  if (!stack) return;

  stack.appendChild(createHardnessRowItem(type, opts));
  syncHardnessButtons();
  updateSummaryValues();
  highlightObservations();
}

function removeHardnessRow(row) {
  if (!row) return;
  row.remove();
  updateSummaryValues();
  highlightObservations();
}

function getDepthRowHardnessNames() {
  const names = { surface: new Set(), core: new Set() };
  for (let i = 1; i <= 5; i += 1) {
    names.surface.add(`s${i}`);
    names.core.add(`r${i}`);
  }
  return names;
}

function restoreObservationHardnessRows() {
  const snapshotEl = document.getElementById("observation-snapshot-data");
  if (!snapshotEl) return;

  let snapshot;
  try {
    snapshot = JSON.parse(snapshotEl.textContent || "{}");
  } catch {
    return;
  }

  const hardnessRows = snapshot.hardness_rows || { surface: [], core: [] };
  const depthNames = getDepthRowHardnessNames();

  ["surface", "core"].forEach((type) => {
    const entries = (hardnessRows[type] || [])
      .filter((entry) => entry?.name && /^(s|r)\d+$/.test(entry.name))
      .sort(
        (a, b) => parseInt(a.name.slice(1), 10) - parseInt(b.name.slice(1), 10),
      );

    entries.forEach((entry) => {
      const depthSet = depthNames[type];
      const idx = entry.name.slice(1);
      const labelInput = document.querySelector(
        `input[name="${type}_label_${idx}"]`,
      );
      const valueInput = document.getElementById(entry.name);

      if (labelInput && entry.label) {
        labelInput.value = entry.label;
      }
      if (valueInput) {
        valueInput.value = entry.value || "";
        return;
      }

      if (depthSet.has(entry.name)) return;
      addHardnessRow(type, {
        name: entry.name,
        label: entry.label || (type === "surface" ? "S" : "R") + idx,
        value: entry.value || "",
      });
    });
  });
}

function addDepthRow() {
  const stack = document.getElementById("depthPcdStack");
  if (!stack) return;

  const depthRows = getDepthPcdRows();
  let lastDepth = 0.7;

  depthRows.forEach((row) => {
    const depth = parseFloat(
      row.querySelector(".depth-value-input")?.value || row.dataset.depth || "",
    );
    if (!isNaN(depth)) lastDepth = depth;
  });

  const newDepth = (lastDepth + 0.1).toFixed(1);
  const pcdHeaders = document.querySelectorAll(
    "#pcd-header-row .pcd-col-header",
  );

  let pcdCells = "";
  pcdHeaders.forEach((header) => {
    const pcdId = header.dataset.pcdId || "1";
    pcdCells += `
      <div class="pcd-cell" data-pcd-id="${pcdId}">
        <div class="pcd-cell-with-remove">
          <input type="text"
                 class="pcd-input"
                 name="pcd_${newDepth.replace(".", "_")}_${pcdId}"
                 id="pcd_${newDepth.replace(".", "_")}_${pcdId}"
                 style="width:100%; text-align:center;">
          <button type="button"
                  class="btn btn-sm btn-danger btn-smaller remove-depth-row"
                  title="Remove row">x</button>
        </div>
      </div>
    `;
  });

  const newRow = document.createElement("div");
  newRow.classList.add("depth-pcd-row", "dynamic-pcd-depth-row");
  newRow.dataset.depth = newDepth;
  newRow.innerHTML = `
  <div class="depth-cell depth-cell-center">
      <input
          type="text"
          class="depth-value-input"
          value="${newDepth}">
  </div>

  <div class="pcd-cells-track">

  ${pcdCells}

  </div>
  `;

  stack.appendChild(newRow);
  updatePcdColumnWidths();
  generateGraph();
  updateEffectiveCaseDepth();
}

document.addEventListener("click", function (e) {
  if (e.target && e.target.id === "addDepthRow") {
    addDepthRow();
    return;
  }

  if (e.target && e.target.classList.contains("remove-depth-row")) {
    const row = e.target.closest(".depth-pcd-row.dynamic-pcd-depth-row");
    if (row) {
      row.remove();
    }
    updatePcdColumnWidths();
    generateGraph();
    updateEffectiveCaseDepth();
  }
});

function updateSummaryValues() {
  const surfaceInputs = Array.from(
    document.querySelectorAll('input[name^="s"]'),
  ).filter((input) => /^s\d+$/.test(input.name));
  const coreInputs = Array.from(
    document.querySelectorAll('input[name^="r"]'),
  ).filter((input) => /^r\d+$/.test(input.name));

  const getValues = (inputs) =>
    inputs.map((input) => parseFloat(input.value)).filter((val) => !isNaN(val));

  const surfaceValues = getValues(surfaceInputs);
  const coreValues = getValues(coreInputs);

  const surfaceSummary = document.getElementById("obs_surface");
  const coreSummary = document.getElementById("obs_core");

  if (surfaceSummary && surfaceValues.length) {
    surfaceSummary.value = `${Math.min(...surfaceValues)} - ${Math.max(...surfaceValues)}`;
  } else if (surfaceSummary) {
    surfaceSummary.value = "";
  }

  if (coreSummary && coreValues.length) {
    coreSummary.value = `${Math.min(...coreValues)} - ${Math.max(...coreValues)}`;
  } else if (coreSummary) {
    coreSummary.value = "";
  }

  highlightObservations();
}

function highlightObservations() {
  const rangeSpecs = {
    obs_surface: {
      min: parseFloat(
        document
          .querySelector('input[name="spec_surface_scale"]')
          ?.value.split("-")[0] || "NaN",
      ),
      max: parseFloat(
        document
          .querySelector('input[name="spec_surface_scale"]')
          ?.value.split("-")[1] || "NaN",
      ),
    },
    obs_core: {
      min: parseFloat(
        document
          .querySelector('input[name="spec_core_scale"]')
          ?.value.split("-")[0] || "NaN",
      ),
      max: parseFloat(
        document
          .querySelector('input[name="spec_core_scale"]')
          ?.value.split("-")[1] || "NaN",
      ),
    },
    obs_depth: {
      min: parseFloat(
        document
          .querySelector('input[name="spec_casedepth_scale"]')
          ?.value.split("-")[0] || "NaN",
      ),
      max: parseFloat(
        document
          .querySelector('input[name="spec_casedepth_scale"]')
          ?.value.split("-")[1] || "NaN",
      ),
    },
  };

  const cellMap = {
    obs_surface: "obs_surface_cell",
    obs_core: "obs_core_cell",
    obs_depth: "obs_depth_cell",
  };

  Object.keys(rangeSpecs).forEach((fieldName) => {
    const input = document.querySelector(`input[name="${fieldName}"]`);
    if (!input) return;

    const cellId = cellMap[fieldName];
    const cell = cellId ? document.getElementById(cellId) : null;

    const valText = input.value.trim();
    let minVal, maxVal;

    if (valText.includes("-")) {
      const parts = valText.split("-").map((p) => parseFloat(p.trim()));
      minVal = parts[0];
      maxVal = parts[1];
    } else {
      const singleVal = parseFloat(valText);
      minVal = maxVal = singleVal;
    }

    const { min, max } = rangeSpecs[fieldName];

    if (isNaN(minVal) || isNaN(maxVal) || isNaN(min) || isNaN(max)) {
      input.classList.remove("validation-error");
      if (cell) {
        cell.classList.remove("cell-error");
      }
      return;
    }

    if (minVal < min || maxVal > max) {
      input.classList.add("validation-error");
      if (cell) {
        cell.classList.add("cell-error");
      }
    } else {
      input.classList.remove("validation-error");
      if (cell) {
        cell.classList.remove("cell-error");
      }
    }
  });
}

function syncMicroToSummary() {
  const summaryCaseMicro = document.querySelector(
    'input[name="obs_case_micro"]',
  );
  const summaryCoreMicro = document.querySelector(
    'input[name="obs_core_micro"]',
  );
  const summaryGbo = document.querySelector('input[name="obs_gbo"]');
  const summaryCarbide = document.querySelector('input[name="obs_carbide"]');
  const microCase = document.querySelector('input[name="case_micro"]');
  const microCore = document.querySelector('input[name="core_micro"]');
  const microGbo = document.querySelector('input[name="gbo_micro"]');
  const microCarbide = document.querySelector('input[name="carbide_micro"]');

  if (summaryCaseMicro && microCase) summaryCaseMicro.value = microCase.value;
  if (summaryCoreMicro && microCore) summaryCoreMicro.value = microCore.value;
  if (summaryGbo && microGbo) summaryGbo.value = microGbo.value;
  if (summaryCarbide && microCarbide) summaryCarbide.value = microCarbide.value;
}

function updateDispositionColor() {
  const dispositionSelect = document.querySelector(
    'select[name="disposition"]',
  );
  if (!dispositionSelect) return;

  const value = dispositionSelect.value;

  dispositionSelect.style.backgroundColor = "";
  dispositionSelect.style.color = "";

  if (value === "Accepted") {
    dispositionSelect.style.backgroundColor = "#28a745";
    dispositionSelect.style.color = "white";
  } else if (value === "Rejected") {
    dispositionSelect.style.backgroundColor = "#ca3c3c";
    dispositionSelect.style.color = "white";
  }
}

document.addEventListener("DOMContentLoaded", function () {
  showMetallurgyFlashMessages();
});

document.addEventListener("DOMContentLoaded", function () {
  const reportForm = document.getElementById("reportForm");
  if (reportForm) {
    const updateButton = document.getElementById("submitReport");
    let confirmationPending = false;
    let reportUpdateSubmitted = false;

    reportForm.addEventListener("submit", function (e) {
      const page = reportForm.dataset.metallurgyPage || "";
      const isReportUpdate = page === "view_report";

      if (isReportUpdate && e.submitter && e.submitter !== updateButton) {
        return;
      }

      if (isReportUpdate) {
        if (confirmationPending || reportUpdateSubmitted) {
          e.preventDefault();
          return;
        }
        confirmationPending = true;
      }

      e.preventDefault();
      const jsonInput = document.getElementById("observation_table_json");
      if (jsonInput && !isReportUpdate) {
        jsonInput.value = JSON.stringify(buildObservationPayload() || {});
      }

      Swal.fire({
        title: isReportUpdate ? "Are you sure?" : "Confirm Submission",
        text:
          isReportUpdate
            ? "Do you want to update this Metallurgical Report?"
            : "Are you sure you want to save and upload this metallurgical report?",
        icon: "question",
        showCancelButton: true,
        confirmButtonColor: "#3085d6",
        cancelButtonColor: "#d33",
        confirmButtonText:
          isReportUpdate ? "Yes, Update" : "Yes, Submit Report",
        cancelButtonText: isReportUpdate ? "No, Cancel" : "Cancel",
        reverseButtons: !isReportUpdate,
      }).then((result) => {
        if (isReportUpdate) confirmationPending = false;
        if (result.isConfirmed) {
          if (jsonInput && isReportUpdate) {
            jsonInput.value = JSON.stringify(buildObservationPayload() || {});
          }
          if (isReportUpdate) reportUpdateSubmitted = true;
          Swal.fire({
            title: "Saving report...",
            allowOutsideClick: false,
            didOpen: () => Swal.showLoading(),
          });
          this.submit();
        }
      });
    });
  }

  document
    .querySelectorAll("input, textarea, select")
    .forEach(function (element) {
      element.addEventListener("keydown", function (e) {
        if (e.key === "Enter") {
          if (this.closest(".observation-grid")) return;
          e.preventDefault();
          const formElements = Array.from(
            document.querySelectorAll("input, textarea, select, button"),
          );
          const currentIndex = formElements.indexOf(this);
          if (currentIndex > -1 && currentIndex < formElements.length - 1) {
            let nextElement = formElements[currentIndex + 1];
            if (
              nextElement.type === "file" ||
              (nextElement.tagName === "BUTTON" &&
                nextElement.type !== "submit")
            ) {
              for (let i = currentIndex + 2; i < formElements.length; i++) {
                if (
                  formElements[i].type !== "file" &&
                  !(
                    formElements[i].tagName === "BUTTON" &&
                    formElements[i].type !== "submit"
                  )
                ) {
                  nextElement = formElements[i];
                  break;
                }
              }
            }
            nextElement.focus();
          }
        }
      });
    });

  const dispositionSelect = document.querySelector(
    'select[name="disposition"]',
  );
  if (dispositionSelect) {
    dispositionSelect.addEventListener("change", updateDispositionColor);
    updateDispositionColor();
  }

  ["case_micro", "core_micro", "gbo_micro", "carbide_micro"].forEach((name) => {
    const microInput = document.querySelector(`input[name="${name}"]`);
    microInput?.addEventListener("input", syncMicroToSummary);
  });

  const specInputs = document.querySelectorAll(
    'input[name="spec_surface_scale"], input[name="spec_core_scale"], input[name="spec_casedepth_scale"]',
  );
  specInputs.forEach((input) => {
    input.addEventListener("input", () => {
      highlightObservations();
    });
  });

  setTimeout(() => {
    generateGraph();
    attachListeners();
    updateEffectiveCaseDepth();
    syncMicroToSummary();
    highlightObservations();
  }, 100);
});

window.addEventListener("load", function () {
  attachListeners();
  updatePcdColumnWidths();
  updateEffectiveCaseDepth();
  highlightObservations();
});

window.addEventListener("resize", function () {
  updatePcdColumnWidths();
});

document.addEventListener("keydown", function (e) {
  if (e.key !== "Enter") return;
  const input = e.target;
  if (input.tagName !== "INPUT") return;
  if (!input.closest(".observation-grid")) return;

  e.preventDefault();

  // Handle PCD inputs: move to next row, same column
  if (input.classList.contains("pcd-input")) {
    const currentCell = input.closest(".pcd-cell");
    const pcdId = currentCell?.dataset.pcdId;
    const currentRow = input.closest(".depth-pcd-row");
    if (pcdId && currentRow) {
      const nextRow = currentRow.nextElementSibling;
      if (nextRow && nextRow.classList.contains("depth-pcd-row")) {
        const nextInput = nextRow.querySelector(
          `.pcd-cell[data-pcd-id="${pcdId}"] input.pcd-input`,
        );
        if (nextInput) {
          nextInput.focus();
          nextInput.select();
          return;
        }
      }
    }
  }

  // Handle Hardness inputs: move to next row, same column
  if (input.classList.contains("hardness-input")) {
    const currentRow = input.closest(".hardness-row-item");
    if (currentRow) {
      const nextRow = currentRow.nextElementSibling;
      if (nextRow && nextRow.classList.contains("hardness-row-item")) {
        const nextInput = nextRow.querySelector(
          ".hardness-value-cell input.hardness-input",
        );
        if (nextInput) {
          nextInput.focus();
          nextInput.select();
          return;
        }
      }
    }
  }

  // Fallback for other inputs in observation grid
  const stack =
    input.closest(".hardness-stack") ||
    input.closest("#depthPcdStack") ||
    input.closest(".depth-pcd-ecd");
  if (!stack) return;

  const inputs = Array.from(stack.querySelectorAll("input")).filter(
    (el) => el.type !== "hidden" && !el.readOnly,
  );
  const currentIndex = inputs.indexOf(input);
  if (currentIndex > -1 && currentIndex < inputs.length - 1) {
    const nextInput = inputs[currentIndex + 1];
    nextInput.focus();
    nextInput.select();
  }
});

let pcdColumnCount = document.querySelectorAll(".pcd-col-header").length || 1;
let nextPcdId = 1;
let chartInstance = null;

function getActivePcdIds() {
  return Array.from(document.querySelectorAll(".pcd-col-header[data-pcd-id]"))
    .map((header) => parseInt(header.dataset.pcdId, 10))
    .filter((id) => Number.isInteger(id));
}

function initializePcdState() {
  const headers = document.querySelectorAll(
    "#pcd-header-row .pcd-col-header, #pcd-header-row-readonly .pcd-col-header",
  );
  headers.forEach((header, index) => {
    if (!header.dataset.pcdId) {
      header.dataset.pcdId = String(index + 1);
    }
  });

  const headerIds = Array.from(headers).map((header) =>
    parseInt(header.dataset.pcdId, 10),
  );
  const maxHeaderId = headerIds.length ? Math.max(...headerIds) : 1;

  document.querySelectorAll(".observation-table tr").forEach((row) => {
    if (
      row.id === "pcd-header-row" ||
      row.id === "addDepthRowContainer" ||
      row.id === "effectiveCaseRow" ||
      row.classList.contains("header-dark") ||
      row.classList.contains("header-light")
    ) {
      return;
    }

    const rowCells = Array.from(row.querySelectorAll("td"));
    let assigned = 0;
    rowCells.forEach((cell) => {
      const input = cell.querySelector('input[name^="pcd_"]');
      if (!input) return;
      assigned += 1;
      cell.classList.add("pcd-cell");
      if (!cell.dataset.pcdId) {
        cell.dataset.pcdId = String(assigned);
      }
    });
  });

  getDepthPcdRows().forEach((row) => {
    row.querySelectorAll(".pcd-cell").forEach((cell, index) => {
      if (!cell.dataset.pcdId) {
        cell.dataset.pcdId = String(index + 1);
      }
    });
  });

  const effectiveRow = document.getElementById("effectiveCaseRow");
  if (effectiveRow) {
    const ecdCells = effectiveRow.querySelectorAll(".ecd-cell");
    ecdCells.forEach((cell, index) => {
      if (!cell.dataset.pcdId) {
        cell.dataset.pcdId = String(index + 1);
      }
    });
  }

  const chartBoxes = document.querySelectorAll(
    "#dynamicChartsWrapper .chart-box",
  );
  chartBoxes.forEach((box, index) => {
    if (!box.dataset.pcdId) {
      box.dataset.pcdId = String(index + 1);
    }
  });

  const ids = getActivePcdIds();
  nextPcdId = Math.max(maxHeaderId, ...(ids.length ? ids : [1])) + 1;
  pcdColumnCount = ids.length || 1;
}

function getPcdInputFromRow(row, pcdId) {
  const directInput = row.querySelector(
    `.pcd-cell[data-pcd-id="${pcdId}"] input.pcd-input`,
  );
  if (directInput) return directInput;

  // Fallback for any rows/cells not yet normalized
  return row.querySelector(`input.pcd-input[name$="_${pcdId}"]`);
}

function getPcdLabelById(pcdId) {
  const headerInput = document.querySelector(
    `#pcd-header-row .pcd-col-header[data-pcd-id="${pcdId}"] .dynamic-pcd-header`,
  );
  const readonlyHeaderCell = document.querySelector(
    `#pcd-header-row-readonly .pcd-col-header[data-pcd-id="${pcdId}"]`,
  );
  const fallback = `PCD ${pcdId}`;
  const label =
    headerInput?.value?.trim() || readonlyHeaderCell?.textContent?.trim();
  return label || fallback;
}

function updatePcdColumnWidths() {
  const grid = document.querySelector(".observation-grid");
  const wrap = document.querySelector(".observation-table-wrap");
  if (!grid) return;

  const depthColWidth = 132;
  const pcdCount = getActivePcdIds().length || 1;
  const wrapWidth = wrap?.clientWidth || grid.clientWidth || 1000;
  const hardnessSectionWidth = Math.max(
    170,
    Math.floor((wrapWidth - depthColWidth - pcdCount * 80) / 2),
  );
  const availableForPcd = Math.max(
    pcdCount * 72,
    wrapWidth - depthColWidth - hardnessSectionWidth * 2,
  );
  const pcdWidthPx = Math.max(
    72,
    Math.min(120, Math.floor(availableForPcd / pcdCount)),
  );
  const depthPcdWidth = depthColWidth + pcdCount * pcdWidthPx;

  grid.style.setProperty("--depth-col-width", `${depthColWidth}px`);
  grid.style.setProperty("--pcd-col-width", `${pcdWidthPx}px`);
  grid.style.setProperty("--depth-pcd-width", `${depthPcdWidth}px`);
  grid.style.setProperty(
    "--hardness-section-width",
    `${hardnessSectionWidth}px`,
  );
  grid.style.minWidth = `${depthPcdWidth + hardnessSectionWidth * 2}px`;
}

function buildObservationPayload() {
  const observationGrid = document.querySelector(".observation-grid");
  if (!observationGrid) return null;

  const pcdIds = getActivePcdIds();
  const pcdHeaders = {};
  pcdIds.forEach((pcdId) => {
    pcdHeaders[pcdId] = getPcdLabelById(pcdId);
  });

  const extraHardnessRows = { surface: [], core: [] };
  document
    .querySelectorAll('input[name^="s"], input[name^="r"]')
    .forEach((input) => {
      if (!/^(s|r)\d+$/.test(input.name)) return;
      const key = input.name.startsWith("s") ? "surface" : "core";
      const idx = input.name.slice(1);
      const labelInput = document.querySelector(
        `input[name="${key}_label_${idx}"]`,
      );
      extraHardnessRows[key].push({
        name: input.name,
        label:
          labelInput?.value?.trim() || `${key === "surface" ? "S" : "R"}${idx}`,
        value: input.value?.trim() || "",
      });
    });

  const depthRows = [];
  getDepthPcdRows().forEach((row, index) => {
    const depth = parseFloat(
      row.querySelector(".depth-value-input")?.value || row.dataset.depth || "",
    );
    if (!depth || isNaN(parseFloat(depth))) return;

    const pcdValues = {};
    pcdIds.forEach((pcdId) => {
      pcdValues[pcdId] = getPcdInputFromRow(row, pcdId)?.value?.trim() || "";
    });

    const sInput = index < 5 ? document.getElementById(`s${index + 1}`) : null;
    const rInput = index < 5 ? document.getElementById(`r${index + 1}`) : null;
    depthRows.push({
      depth,
      pcd_values: pcdValues,
      surface: sInput?.value?.trim() || "",
      core: rInput?.value?.trim() || "",
    });
  });

  const effectiveCaseDepth = {};
  pcdIds.forEach((pcdId) => {
    effectiveCaseDepth[pcdId] =
      document
        .querySelector(`input[name="effective_case_depth_${pcdId}"]`)
        ?.value?.trim() || "";
  });

  const specCaseDepth = {};
  document.querySelectorAll(".dynamic-spec-ecd").forEach((input) => {
    const pcdId = input.name.split("_").pop();
    specCaseDepth[pcdId] = input.value?.trim() || "";
  });

  return {
    pcd_ids: pcdIds,
    pcd_headers: pcdHeaders,
    depth_values: depthRows,
    effective_case_depth: effectiveCaseDepth,
    spec_case_depth: specCaseDepth,
    spec_surface:
      document
        .querySelector('input[name="spec_surface_scale"]')
        ?.value?.trim() || "",
    spec_core:
      document.querySelector('input[name="spec_core_scale"]')?.value?.trim() ||
      "",
    cut_off_value: document.getElementById("cutOffInput")?.value || "",
    hardness_rows: extraHardnessRows,
    summary: {
      surface: document.getElementById("obs_surface")?.value || "",
      core: document.getElementById("obs_core")?.value || "",
      depth: document.getElementById("obs_depth")?.value || "",
      case_micro:
        document.querySelector('input[name="obs_case_micro"]')?.value || "",
      core_micro:
        document.querySelector('input[name="obs_core_micro"]')?.value || "",
      gbo: document.querySelector('input[name="obs_gbo"]')?.value || "",
      carbide: document.querySelector('input[name="obs_carbide"]')?.value || "",
    },
  };
}

function syncSummaryEcdTable() {
  const specContainer = document.getElementById("summarySpecEcdContainer");
  const obsContainer = document.getElementById("summaryObsEcdContainer");
  const masterSpec = document.getElementById("spec_casedepth_scale_master");
  const ids = getActivePcdIds();

  if (!specContainer || !obsContainer || !masterSpec) return;

  const defaultSpec = masterSpec.value || "";
  const existingSpecValues = {};
  document.querySelectorAll(".dynamic-spec-ecd").forEach((input) => {
    const pcdId = input.name.split("_").pop();
    existingSpecValues[pcdId] = input.value;
  });
  specContainer.innerHTML = "";
  obsContainer.innerHTML = "";

  const specTable = document.createElement("table");
  specTable.className = "summary-ecd-table";
  const obsTable = document.createElement("table");
  obsTable.className = "summary-ecd-table";

  ids.forEach((pcdId, index) => {
    const label = getPcdLabelById(pcdId);

    const specRow = document.createElement("tr");
    const specValue = existingSpecValues[String(pcdId)] ?? defaultSpec;
    specRow.innerHTML = `
      <td class="summary-ecd-label-cell">${label}</td>
      <td class="summary-ecd-value-cell">
        <input type="text" autocomplete="off" class="dynamic-spec-ecd" name="spec_casedepth_scale_${pcdId}" value="${specValue}">
      </td>
    `;
    specTable.appendChild(specRow);

    const obsVal =
      document.querySelector(`input[name="effective_case_depth_${pcdId}"]`)
        ?.value || "";
    const obsRow = document.createElement("tr");
    obsRow.innerHTML = `
      <td class="summary-ecd-label-cell">${label}</td>
      <td class="summary-ecd-value-cell">
        <input type="text" autocomplete="off" readonly value="${obsVal}">
      </td>
    `;
    obsTable.appendChild(obsRow);

    if (index === 0) {
      const firstSpecInput = specRow.querySelector("input");
      if (firstSpecInput) {
        masterSpec.value = firstSpecInput.value;
      }
    }
  });

  specContainer.appendChild(specTable);
  obsContainer.appendChild(obsTable);
}

// ================= UPDATE TOP HEADER COLSPAN =================

function updateObservationColspan() {}

function updateSpecialRows() {}

// ================= MAIN CLICK EVENT =================

document.addEventListener("click", function (e) {
  // ==================================================
  // ADD COLUMN
  // ==================================================

  if (e.target.classList.contains("add-col")) {
    const headerRow = document.getElementById("pcd-header-row");
    const effectiveRow = document.getElementById("effectiveCaseRow");
    if (!headerRow || !effectiveRow) return;

    const pcdId = nextPcdId++;
    pcdColumnCount = getActivePcdIds().length + 1;

    const headerCell = document.createElement("div");
    headerCell.classList.add("pcd-col-header");
    headerCell.dataset.pcdId = String(pcdId);
    headerCell.innerHTML = `
            <div class="pcd-header-wrapper">
                <input type="text"
                       value="PCD ${pcdId}"
                       class="pcd-header-input dynamic-pcd-header">
                <button type="button"
                        class="btn btn-danger btn-sm remove-col">
                    x
                </button>
            </div>
        `;
    headerRow.appendChild(headerCell);

    getDepthPcdRows().forEach((row) => {
      const depth =
        row.querySelector(".depth-value-input")?.value ||
        row.dataset.depth ||
        "";
      const depthKey = depth.replace(".", "_");
      const track = row.querySelector(".pcd-cells-track");
      if (!track) return;

      const cell = document.createElement("div");
      cell.classList.add("pcd-cell");
      cell.dataset.pcdId = String(pcdId);
      cell.innerHTML = `
                <input type="text"
                       class="pcd-input dynamic-pcd-input"
                       name="pcd_${depthKey}_${pcdId}"
                       id="pcd_${depthKey}_${pcdId}">
            `;
      track.appendChild(cell);
    });

    const ecdTrack = effectiveRow.querySelector(".ecd-cells-track");
    if (ecdTrack) {
      const ecdCell = document.createElement("div");
      ecdCell.className = "ecd-cell";
      ecdCell.dataset.pcdId = String(pcdId);
      ecdCell.innerHTML = `<input type="text" autocomplete="off" name="effective_case_depth_${pcdId}" class="ecd-input" readonly>`;
      ecdTrack.appendChild(ecdCell);
    }

    pcdColumnCount = getActivePcdIds().length;
    updatePcdColumnWidths();
    syncSummaryEcdTable();
    generateGraph();
    updateEffectiveCaseDepth();
  }

  // ==================================================
  // REMOVE COLUMN
  // ==================================================

  if (e.target.classList.contains("remove-col")) {
    const headerCell = e.target.closest(".pcd-col-header");

    if (!headerCell) return;
    const pcdId = parseInt(headerCell.dataset.pcdId, 10);
    if (!Number.isInteger(pcdId)) return;
    if (getActivePcdIds().length <= 1) return;

    headerCell.remove();

    document
      .querySelectorAll(`.observation-grid .pcd-cell[data-pcd-id="${pcdId}"]`)
      .forEach((cell) => cell.remove());

    document
      .querySelectorAll(`#effectiveCaseRow .ecd-cell[data-pcd-id="${pcdId}"]`)
      .forEach((cell) => cell.remove());

    pcdColumnCount = getActivePcdIds().length;

    updatePcdColumnWidths();
    syncSummaryEcdTable();
    generateGraph();
    updateEffectiveCaseDepth();
  }

  if (e.target.closest(".add-hardness-btn")) {
    const button = e.target.closest(".add-hardness-btn");
    const type = button.dataset.type;
    if (type === "surface" || type === "core") {
      addHardnessRow(type);
      return;
    }
  }

  if (e.target.classList.contains("remove-hardness-row")) {
    const row = e.target.closest(".hardness-row-item.dynamic-hardness-row");
    if (!row) return;

    removeHardnessRow(row);
    return;
  }
});

if (document.querySelector(".observation-grid")) {
  initializePcdState();
  restoreObservationHardnessRows();
  updatePcdColumnWidths();
  syncSummaryEcdTable();
  syncHardnessButtons();
}

// =====================================================
// SINGLE COMBINED CHART
// =====================================================

function generateGraph() {
  const cutOffVal =
    parseFloat(document.getElementById("cutOffInput")?.value) || 500;
  const depthRows = getDepthPcdRows();
  const activePcdIds = getActivePcdIds();
  const canvas = document.getElementById("caseDepthChart_1");
  if (!canvas) return;

  const allDepths = depthRows
    .map((row) =>
      parseFloat(
        row.querySelector(".depth-value-input")?.value ||
          row.dataset.depth ||
          "",
      ),
    )
    .filter((depth) => !isNaN(depth));
  const labels = [...new Set(allDepths)];
  const datasets = [];
  const palette = [
    "#3b82f6",
    "#f97316",
    "#14b8a6",
    "#8b5cf6",
    "#ef4444",
    "#0ea5e9",
  ];

  activePcdIds.forEach((pcdId, index) => {
    const valuesByDepth = {};
    depthRows.forEach((row) => {
      const depth = parseFloat(
        row.querySelector(".depth-value-input")?.value ||
          row.dataset.depth ||
          "",
      );
      if (isNaN(depth)) return;
      const pcdInput = getPcdInputFromRow(row, pcdId);
      let rawValue = pcdInput?.value?.trim() || "";
      if (!rawValue) {
        const pcdCell = row.querySelector(`.pcd-cell[data-pcd-id="${pcdId}"]`);
        rawValue = pcdCell?.textContent?.trim() || "";
      }
      const value = parseFloat(rawValue);
      valuesByDepth[depth] = isNaN(value) ? null : value;
    });

    const color = palette[index % palette.length];
    datasets.push({
      label: getPcdLabelById(pcdId),
      data: labels.map((depth) => valuesByDepth[depth] ?? null),
      borderColor: color,
      backgroundColor: color,
      fill: false,
      tension: 0.25,
      pointRadius: 4,
      pointHoverRadius: 6,
      spanGaps: false,
    });
  });

  datasets.push({
    label: "Cut Off Value",
    data: labels.map(() => cutOffVal),
    borderColor: "#d97706",
    backgroundColor: "#d97706",
    borderDash: [8, 6],
    fill: false,
    tension: 0,
    pointRadius: 2,
    pointHoverRadius: 3,
  });

  const plottedValues = [];
  datasets.forEach((set) => {
    (set.data || []).forEach((value) => {
      if (typeof value === "number" && !isNaN(value)) plottedValues.push(value);
    });
  });
  const yMinRaw = plottedValues.length ? Math.min(...plottedValues) : 100;
  const yMaxRaw = plottedValues.length ? Math.max(...plottedValues) : 1000;
  const yPadding = Math.max(20, Math.ceil((yMaxRaw - yMinRaw) * 0.1));
  const yMin = Math.max(0, Math.floor(yMinRaw - yPadding));
  const yMax = Math.ceil(yMaxRaw + yPadding);

  const ctx = canvas.getContext("2d");
  if (chartInstance) {
    chartInstance.destroy();
  }
  Chart.register(ChartDataLabels);
  chartInstance = new Chart(ctx, {
    type: "line",
    data: { labels, datasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,

      plugins: {
        legend: {
          display: true,
        },

        datalabels: {
          display: true,
          color: "#000000b9",
          anchor: "end",
          align: "top",
          offset: 8,
          clamp: true,
          font: {
            size: 10,
            weight: "bold",
          },
          formatter: function (value, context) {
            if (context.dataset.label === "Cut Off Value") return "";
            return value;
          },
        },
      },

      scales: {
        x: {
          title: {
            display: true,
            text: "Case Depth (mm)",
          },
        },
        y: {
          title: {
            display: true,
            text: "Value",
          },
          min: yMin,
          max: yMax,
        },
      },
    },
  });
}
document.addEventListener("input", function (e) {
  if (!e.target.classList.contains("depth-value-input")) return;

  const row = e.target.closest(".depth-pcd-row");

  row.dataset.depth = e.target.value;

  generateGraph();

  updateEffectiveCaseDepth();
});
// =====================================================
// DYNAMIC ECD CALCULATION
// =====================================================

function updateEffectiveCaseDepth() {
  const cutOffInput = document.getElementById("cutOffInput");

  const cutOffVal = parseFloat(cutOffInput?.value);

  if (isNaN(cutOffVal)) return;

  const tableRows = getDepthPcdRows();
  if (!tableRows.length) return;

  const activePcdIds = getActivePcdIds();
  const summaryCaseDepth = document.getElementById("obs_depth");
  if (summaryCaseDepth && activePcdIds.length === 0) {
    summaryCaseDepth.value = "";
  }
  for (const pcdId of activePcdIds) {
    const dataPoints = [];

    tableRows.forEach((row) => {
      const depthText =
        row.querySelector(".depth-value-input")?.value ||
        row.dataset.depth ||
        "";

      if (!depthText) return;

      const depth = parseFloat(depthText);

      const inputElem = getPcdInputFromRow(row, pcdId);

      if (!inputElem) return;

      const value = parseFloat(inputElem.value);

      if (!isNaN(depth) && !isNaN(value)) {
        dataPoints.push({
          depth,
          value,
        });
      }
    });

    const effectiveInput = document.querySelector(
      `input[name="effective_case_depth_${pcdId}"]`,
    );
    if (dataPoints.length === 0) {
      if (effectiveInput) effectiveInput.value = "";
      continue;
    }

    dataPoints.sort((a, b) => a.depth - b.depth);

    let effectiveDepth = null;

    const values = dataPoints.map((p) => p.value);

    const depths = dataPoints.map((p) => p.depth);

    const maxVal = Math.max(...values);

    const minVal = Math.min(...values);

    // =====================================================
    // ECD CALCULATION
    // =====================================================

    if (cutOffVal >= maxVal) {
      const idx = values.indexOf(maxVal);

      effectiveDepth = depths[idx];
    } else if (cutOffVal <= minVal) {
      const idx = values.indexOf(minVal);

      effectiveDepth = depths[idx];
    } else {
      // EXACT MATCH

      for (let i = 0; i < dataPoints.length; i++) {
        if (dataPoints[i].value === cutOffVal) {
          effectiveDepth = dataPoints[i].depth;

          break;
        }
      }

      // INTERPOLATION

      if (effectiveDepth === null) {
        for (let i = 0; i < dataPoints.length - 1; i++) {
          const p1 = dataPoints[i];

          const p2 = dataPoints[i + 1];

          if (
            (cutOffVal >= p1.value && cutOffVal <= p2.value) ||
            (cutOffVal <= p1.value && cutOffVal >= p2.value)
          ) {
            const slope = (p2.value - p1.value) / (p2.depth - p1.depth);

            if (slope === 0) {
              effectiveDepth = (p1.depth + p2.depth) / 2;
            } else {
              effectiveDepth = p1.depth + (cutOffVal - p1.value) / slope;
            }

            effectiveDepth = parseFloat(effectiveDepth.toFixed(3));

            break;
          }
        }
      }
    }

    // =====================================================
    // UPDATE ECD INPUT
    // =====================================================

    if (effectiveInput) {
      effectiveInput.value = effectiveDepth ?? "";
    }

    // FIRST COLUMN -> SUMMARY

    if (pcdId === activePcdIds[0] && summaryCaseDepth) {
      summaryCaseDepth.value = effectiveDepth ?? "";
    }
  }

  syncSummaryEcdTable();
  highlightObservations();
}
