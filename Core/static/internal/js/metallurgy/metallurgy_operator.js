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
    { inputId: "micro_nmtp", previewId: "preview_scale" },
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
    preview.src = "#";
    preview.style.display = "none";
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
      removeFile("micro_nmtp", "preview_scale"),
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
    };
    reader.readAsDataURL(file);
  } else if (preview) {
    preview.style.display = "none";
  }
}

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
  previewImage(this, "preview_scale");
});

function generateGraph() {
  const addRow = document.getElementById("addDepthRowContainer");
  if (!addRow) return;

  const tableRows = addRow.parentNode.querySelectorAll("tr");
  const cutOffVal =
    parseFloat(document.getElementById("cutOffInput")?.value) || 500;

  const depths = [];
  const rootDia = [];
  const cutOff = [];

  tableRows.forEach((row) => {
    const cells = row.querySelectorAll("td");
    if (cells.length >= 2) {
      const depthText = cells[0]?.innerText?.trim();
      const depth = parseFloat(depthText);
      const pcdInput = cells[1]?.querySelector("input");
      const pcdValue = pcdInput ? parseFloat(pcdInput.value) : NaN;

      if (!isNaN(depth) && !isNaN(pcdValue)) {
        depths.push(depth);
        rootDia.push(pcdValue);
        cutOff.push(cutOffVal);
      }
    }
  });

  const canvas = document.getElementById("caseDepthChart");
  if (!canvas) return;

  const ctx = canvas.getContext("2d");
  if (window.caseDepthChartInstance) {
    window.caseDepthChartInstance.destroy();
  }

  window.caseDepthChartInstance = new Chart(ctx, {
    type: "line",
    data: {
      labels: depths,
      datasets: [
        {
          label: "Root Dia",
          data: rootDia,
          borderColor: "blue",
          backgroundColor: "blue",
          fill: false,
          tension: 0.3,
          pointStyle: "circle",
          pointRadius: 5,
        },
        {
          label: `Cut Off (${cutOffVal})`,
          data: cutOff,
          borderColor: "brown",
          backgroundColor: "brown",
          fill: false,
          tension: 0.3,
          pointStyle: "rect",
          pointRadius: 0,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: true } },
      scales: {
        x: { title: { display: true, text: "Case Depth (mm)" } },
        y: { title: { display: true, text: "Value" }, min: 200, max: 1000 },
      },
    },
  });
}

function updateEffectiveCaseDepth() {
  const cutOffInput = document.getElementById("cutOffInput");
  const cutOffVal = parseFloat(cutOffInput?.value);
  if (isNaN(cutOffVal)) return;

  const addRow = document.getElementById("addDepthRowContainer");
  if (!addRow) return;

  const tableRows = Array.from(addRow.parentNode.querySelectorAll("tr")).filter(
    (row) => {
      const firstCell = row.cells?.[0];
      return firstCell && !isNaN(parseFloat(firstCell.innerText));
    },
  );

  const dataPoints = [];
  for (let row of tableRows) {
    const cells = row.querySelectorAll("td");
    if (cells.length >= 2) {
      const depthText = cells[0].innerText.trim();
      const inputElem = cells[1].querySelector("input");
      if (!depthText || !inputElem) continue;

      const depth = parseFloat(depthText);
      const value = parseFloat(inputElem.value);
      if (!isNaN(depth) && !isNaN(value)) {
        dataPoints.push({ depth, value });
      }
    }
  }

  if (dataPoints.length === 0) return;

  dataPoints.sort((a, b) => a.depth - b.depth);

  let effectiveDepth = null;
  const values = dataPoints.map((p) => p.value);
  const depths = dataPoints.map((p) => p.depth);
  const maxVal = Math.max(...values);
  const minVal = Math.min(...values);

  if (cutOffVal >= maxVal) {
    const idx = values.indexOf(maxVal);
    effectiveDepth = depths[idx];
  } else if (cutOffVal <= minVal) {
    const idx = values.indexOf(minVal);
    effectiveDepth = depths[idx];
  } else {
    for (let i = 0; i < dataPoints.length; i++) {
      if (dataPoints[i].value === cutOffVal) {
        effectiveDepth = dataPoints[i].depth;
        break;
      }
    }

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

  if (effectiveDepth === null) return;

  const effectiveInput = document.querySelector(
    'input[name="effective_case_depth"]',
  );
  if (effectiveInput) {
    effectiveInput.value = effectiveDepth;
  }

  const summaryCaseDepth = document.getElementById("obs_depth");
  if (summaryCaseDepth) {
    summaryCaseDepth.value = effectiveDepth;
  }

  highlightObservations();
}

function attachListeners() {
  const cutOffInput = document.getElementById("cutOffInput");
  if (cutOffInput) {
    cutOffInput.addEventListener("input", () => {
      updateEffectiveCaseDepth();
      generateGraph();
      highlightObservations();
    });
  }

  const addRow = document.getElementById("addDepthRowContainer");
  if (!addRow) return;

  addRow.parentNode.addEventListener("input", function (e) {
    if (e.target && e.target.matches('td:nth-child(2) input[type="text"]')) {
      updateEffectiveCaseDepth();
      generateGraph();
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

document.getElementById("addDepthRow")?.addEventListener("click", function () {
  const addRow = document.getElementById("addDepthRowContainer");
  if (!addRow) return;

  let lastRow = addRow.previousElementSibling;
  let lastDepth = 0.7;

  while (lastRow && lastRow.id !== "effectiveCaseRow") {
    const cellText = lastRow?.cells[0]?.innerText?.trim();
    if (cellText && !isNaN(parseFloat(cellText))) {
      lastDepth = parseFloat(cellText);
      break;
    }
    lastRow = lastRow.previousElementSibling;
  }

  let newDepth = (lastDepth + 0.1).toFixed(1);
  const sampleIndex = Math.floor(newDepth * 10) + 1;
  const newRow = document.createElement("tr");
  newRow.innerHTML = `
        <td>${newDepth}</td>
        <td><input type="text" name="pcd_${newDepth.replace(".", "_")}" style="width:100%; text-align:center;"></td>
        <td>S${sampleIndex}</td>
        <td><input type="text" name="s${sampleIndex}" id="s${sampleIndex}" style="width:100%; text-align:center;"></td>
        <td>R${sampleIndex}</td>
        <td><input type="text" name="r${sampleIndex}" id="r${sampleIndex}" style="width:80%; text-align:center;"> <button type="button" class="btn btn-sm btn-danger btn-smaller remove-depth-row">x</button></td>
    `;
  addRow.parentNode.insertBefore(newRow, addRow);
  generateGraph();
  updateEffectiveCaseDepth();
});

document.addEventListener("click", function (e) {
  if (e.target && e.target.classList.contains("remove-depth-row")) {
    e.target.closest("tr").remove();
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

  const microCase = document.querySelector('input[name="case_micro"]');
  const microCore = document.querySelector('input[name="core_micro"]');
  const microGbo = document.querySelector('input[name="gbo_micro"]');

  if (summaryCaseMicro && microCase) summaryCaseMicro.value = microCase.value;
  if (summaryCoreMicro && microCore) summaryCoreMicro.value = microCore.value;
  if (summaryGbo && microGbo) summaryGbo.value = microGbo.value;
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
  const reportForm = document.getElementById("reportForm");
  if (reportForm) {
    reportForm.addEventListener("submit", function (e) {
      e.preventDefault();

      Swal.fire({
        title: "Confirm Submission",
        text: "Are you sure you want to save and upload this metallurgical report?",
        icon: "question",
        showCancelButton: true,
        confirmButtonColor: "#3085d6",
        cancelButtonColor: "#d33",
        confirmButtonText: "Yes, Submit Report",
        cancelButtonText: "Cancel",
        reverseButtons: true,
      }).then((result) => {
        if (result.isConfirmed) {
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

  ["case_micro", "core_micro", "gbo_micro"].forEach((name) => {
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
  updateEffectiveCaseDepth();
  highlightObservations();
});

document.addEventListener("keydown", function (e) {
  if (e.key === "Enter") {
    const input = e.target;
    if (input.tagName !== "INPUT") return;

    e.preventDefault();

    const td = input.closest("td");
    const tr = input.closest("tr");
    if (!td || !tr) return;

    const cellIndex = td.cellIndex;
    const nextRow = tr.nextElementSibling;

    if (nextRow) {
      const nextCell = nextRow.cells[cellIndex];
      const nextInput = nextCell?.querySelector("input");

      if (nextInput) {
        nextInput.focus();
        nextInput.select();
      }
    }
  }
});
