// DOM Ready
document.addEventListener("DOMContentLoaded", function () {
  // Micro photo preview handlers
  const inputs = [
    { inputId: "micro_case", previewId: "preview_case" },
    { inputId: "micro_core", previewId: "preview_core" },
    { inputId: "micro_scale", previewId: "preview_scale" },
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
          preview.classList.remove("d-none");
        };
        reader.readAsDataURL(file);
      } else {
        preview.classList.add("d-none");
      }
    });

    preview.addEventListener("click", function () {
      const modalImg = document.getElementById("modalImage");
      if (modalImg && this.src) {
        modalImg.src = this.src;
        const modal = new bootstrap.Modal(
          document.getElementById("imageModal"),
        );
        modal.show();
      }
    });
  });

  // Remove file buttons
  function removeFile(inputId, previewId) {
    const input = document.getElementById(inputId);
    const preview = document.getElementById(previewId);
    if (input) input.value = "";
    if (preview) {
      preview.src = "#";
      preview.classList.add("d-none");
    }
  }

  document
    .getElementById("remove_case")
    ?.addEventListener("click", () => removeFile("micro_case", "preview_case"));
  document
    .getElementById("remove_core")
    ?.addEventListener("click", () => removeFile("micro_core", "preview_core"));
  document
    .getElementById("remove_scale")
    ?.addEventListener("click", () =>
      removeFile("micro_scale", "preview_scale"),
    );

  // SweetAlert form submission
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
          reportForm.submit();
        }
      });
    });
  }

  // Enter key navigation
  document.querySelectorAll("input, textarea, select").forEach((element) => {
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
            (nextElement.tagName === "BUTTON" && nextElement.type !== "submit")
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

  // Add depth row
  document
    .getElementById("addDepthRow")
    ?.addEventListener("click", function () {
      const addRow = document.getElementById("addDepthRowContainer");
      if (!addRow) return;
      const depthRows = Array.from(
        addRow.parentNode.querySelectorAll(".depth-input"),
      );
      let lastDepth = 0.7;
      if (depthRows.length > 0) {
        const lastInput = depthRows[depthRows.length - 1];
        lastDepth = parseFloat(lastInput?.value) || 0.7;
      }
      const newDepth = (lastDepth + 0.1).toFixed(1);
      const sampleIndex = Math.floor(newDepth * 10) + 1;
      const newRow = document.createElement("tr");
      newRow.innerHTML = `
            <td><input type="text" value="${newDepth}" class="input-full depth-input" readonly></td>
            <td><input type="text" name="pcd_${newDepth.replace(".", "_")}" class="input-full pcd-input"></td>
            <td>S${sampleIndex}</td>
            <td><input type="text" name="s${sampleIndex}" class="input-full surface-input"></td>
            <td>R${sampleIndex}</td>
            <td><input type="text" name="r${sampleIndex}" class="input-full core-input"> <button type="button" class="btn btn-sm btn-danger btn-smaller remove-depth-row">x</button></td>
        `;
      addRow.parentNode.insertBefore(newRow, addRow);
      updateSummaryValues();
      generateGraph();
      updateEffectiveCaseDepth();
    });

  // Remove depth row (delegated)
  document.addEventListener("click", function (e) {
    if (e.target.classList.contains("remove-depth-row")) {
      const row = e.target.closest("tr");
      if (row) row.remove();
      generateGraph();
      updateEffectiveCaseDepth();
    }
  });

  // Generate chart
  function generateGraph() {
    const depths = [];
    const rootDia = [];
    const cutOff = [];

    const addRow = document.getElementById("addDepthRowContainer");
    if (!addRow) return;
    const tableRows = addRow.parentNode.querySelectorAll("tr");
    const cutOffVal =
      parseFloat(document.getElementById("cutOffInput").value) || 500;

    tableRows.forEach((row) => {
      const cells = row.querySelectorAll("td");
      if (cells.length >= 2 && cells[0].querySelector("input")) {
        const depthInput = cells[0].querySelector("input");
        const pcdInput = cells[1].querySelector("input");
        const depth = parseFloat(depthInput?.value);
        const pcdValue = parseFloat(pcdInput?.value);
        if (!isNaN(depth) && !isNaN(pcdValue)) {
          depths.push(depth);
          rootDia.push(pcdValue);
          cutOff.push(cutOffVal);
        }
      }
    });

    const ctx = document.getElementById("caseDepthChart").getContext("2d");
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
            label: "Cut Off Value",
            data: cutOff,
            borderColor: "brown",
            backgroundColor: "brown",
            fill: false,
            borderDash: [5, 5],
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

  // Graph updates on input change (use delegation for dynamic rows)
  document.addEventListener("input", function (e) {
    if (
      e.target.classList.contains("pcd-input") ||
      e.target.id === "cutOffInput"
    ) {
      generateGraph();
      updateEffectiveCaseDepth();
    }
  });

  // Initialize chart on load
  generateGraph();

  // Update Effective Case Depth
  function updateEffectiveCaseDepth() {
    const cutOffInput = document.getElementById("cutOffInput");
    const cutOffVal = parseFloat(cutOffInput.value);
    if (isNaN(cutOffVal)) return;

    const addRow = document.getElementById("addDepthRowContainer");
    const tableRows = Array.from(addRow.parentNode.querySelectorAll("tr"));
    const dataPoints = [];
    for (let row of tableRows) {
      const cells = row.querySelectorAll("td");
      if (cells.length >= 2) {
        const depthInput = cells[0].querySelector("input");
        const pcdInput = cells[1].querySelector("input");
        if (!depthInput || !pcdInput) continue;
        const depth = parseFloat(depthInput.value);
        const value = parseFloat(pcdInput.value);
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
            effectiveDepth =
              slope === 0
                ? (p1.depth + p2.depth) / 2
                : p1.depth + (cutOffVal - p1.value) / slope;
            effectiveDepth = parseFloat(effectiveDepth.toFixed(3));
            break;
          }
        }
      }
    }

    if (effectiveDepth !== null) {
      const effectiveInput = document.querySelector(
        "input[name='effective_case_depth']",
      );
      if (effectiveInput) effectiveInput.value = effectiveDepth;
    }
  }

  // Initialize effective depth on load
  cutOffInput = document.getElementById("cutOffInput");
  if (cutOffInput) {
    cutOffInput.addEventListener("input", updateEffectiveCaseDepth);
  }
  updateEffectiveCaseDepth();

  // Summary value updates
  function updateSummaryValues() {
    const surfaceInputs = Array.from(
      document.querySelectorAll("input[name^='s']"),
    ).filter((input) => /^s\d+$/.test(input.name));
    const coreInputs = Array.from(
      document.querySelectorAll("input[name^='r']"),
    ).filter((input) => /^r\d+$/.test(input.name));
    const getValues = (inputs) =>
      inputs
        .map((input) => parseFloat(input.value))
        .filter((val) => !isNaN(val));
    const surfaceValues = getValues(surfaceInputs);
    const coreValues = getValues(coreInputs);
    const surfaceSummary = document.querySelector("input[name='obs_surface']");
    const coreSummary = document.querySelector("input[name='obs_core']");
    if (surfaceSummary && surfaceValues.length)
      surfaceSummary.value = `${Math.min(...surfaceValues)} - ${Math.max(...surfaceValues)}`;
    if (coreSummary && coreValues.length)
      coreSummary.value = `${Math.min(...coreValues)} - ${Math.max(...coreValues)}`;
    highlightObservations();
  }

  // Validation highlighting
  function highlightObservations() {
    const rangeSpecs = {
      obs_surface: {
        min: parseFloat("{{ ticket.spec_surface_min|default:'' }}"),
        max: parseFloat("{{ ticket.spec_surface_max|default:'' }}"),
      },
      obs_core: {
        min: parseFloat("{{ ticket.spec_core_min|default:'' }}"),
        max: parseFloat("{{ ticket.spec_core_max|default:'' }}"),
      },
      obs_depth: {
        min: parseFloat("{{ ticket.spec_casedepth_min|default:'' }}"),
        max: parseFloat("{{ ticket.spec_casedepth_max|default:'' }}"),
      },
    };
    const exactSpecs = {
      obs_case_micro: parseFloat("{{ ticket.case_micro_spec|default:'' }}"),
      obs_core_micro: parseFloat("{{ ticket.core_micro_spec|default:'' }}"),
      obs_gbo: parseFloat("{{ ticket.spec_gbo|default:'' }}"),
    };

    Object.keys(rangeSpecs).forEach((fieldName) => {
      const input = document.querySelector(`input[name="${fieldName}"]`);
      if (!input) return;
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
        input.style.border = "";
        input.style.backgroundColor = "";
        return;
      }
      input.style.border = minVal < min || maxVal > max ? "2px solid red" : "";
      input.style.backgroundColor =
        minVal < min || maxVal > max ? "#ffe6e6" : "";
    });

    Object.keys(exactSpecs).forEach((fieldName) => {
      const input = document.querySelector(`input[name="${fieldName}"]`);
      if (!input) return;
      const val = parseFloat(input.value);
      const spec = exactSpecs[fieldName];
      if (isNaN(val) || isNaN(spec)) {
        input.style.border = "";
        input.style.backgroundColor = "";
        return;
      }
      input.style.border = val !== spec ? "2px solid red" : "";
      input.style.backgroundColor = val !== spec ? "#ffe6e6" : "";
    });
  }

  // Attach validation listeners
  [
    "obs_surface",
    "obs_core",
    "obs_depth",
    "obs_case_micro",
    "obs_core_micro",
    "obs_gbo",
  ].forEach((name) => {
    const input = document.querySelector(`input[name="${name}"]`);
    input?.addEventListener("input", highlightObservations);
  });
  highlightObservations();

  // Disposition color
  function updateDispositionColor() {
    const select = document.querySelector("select[name='disposition']");
    if (!select) return;
    select.style.backgroundColor =
      select.value === "Accepted"
        ? "#28a745"
        : select.value === "Rejected"
          ? "#3782c0"
          : select.value === "Hold"
            ? "#ffc107"
            : "";
    select.style.color =
      select.value === "Accepted" || select.value === "Rejected"
        ? "white"
        : select.value === "Hold"
          ? "black"
          : "";
  }
  const dispositionSelect = document.querySelector(
    "select[name='disposition']",
  );
  dispositionSelect?.addEventListener("change", updateDispositionColor);
  window.addEventListener("load", updateDispositionColor);

  // Summary sync for microstructure
  function syncMicroToSummary() {
    const summaryCaseMicro = document.querySelector(
      "input[name='obs_case_micro']",
    );
    const summaryCoreMicro = document.querySelector(
      "input[name='obs_core_micro']",
    );
    const summaryGbo = document.querySelector("input[name='obs_gbo']");
    const microCase = document.querySelector("input[name='case_micro']");
    const microCore = document.querySelector("input[name='core_micro']");
    const microGbo = document.querySelector("input[name='gbo_micro']");
    if (summaryCaseMicro && microCase) summaryCaseMicro.value = microCase.value;
    if (summaryCoreMicro && microCore) summaryCoreMicro.value = microCore.value;
    if (summaryGbo && microGbo) summaryGbo.value = microGbo.value;
  }
  window.addEventListener("load", syncMicroToSummary);
  ["case_micro", "core_micro", "gbo_micro"].forEach((name) => {
    const input = document.querySelector(`input[name="${name}"]`);
    input?.addEventListener("input", syncMicroToSummary);
  });

  // Initial calls
  updateSummaryValues();
  updateEffectiveCaseDepth();
  generateGraph();
});
