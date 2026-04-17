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
  const reportNo = document.getElementById("mainPage").dataset.reportNo;

  const verifyBtn = document.getElementById("verifyBtn");
  const approveBtn = document.getElementById("approveBtn");

  if (verifyBtn) {
    verifyBtn.addEventListener("click", function () {
      fetch(`/metallurgy/verify/${reportNo}/`, {
        method: "POST",
        headers: {
          "X-CSRFToken": csrftoken,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ action: "verify" }),
      })
        .then((res) => res.json())
        .then((data) => {
          if (data.status === "success") {
            document.getElementById("verifiedBy").innerHTML =
              `<span>Verified by ${data.verified_by}</span>`;
          } else {
            alert("Verification failed");
          }
        });
    });
  }

  if (approveBtn) {
    approveBtn.addEventListener("click", function () {
      fetch(`/metallurgy/approve/${reportNo}/`, {
        method: "POST",
        headers: {
          "X-CSRFToken": csrftoken,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ action: "approve" }),
      })
        .then((res) => res.json())
        .then((data) => {
          if (data.status === "success") {
            document.getElementById("approvedBy").innerHTML =
              `<span>Approved by ${data.approved_by}</span>`;
          } else {
            alert("Approval failed");
          }
        });
    });
  }
});

// ✅ Image preview logic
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

// Attach listeners after DOM is ready
document.addEventListener("DOMContentLoaded", function () {
  const caseInput = document.getElementById("micro_case");
  const coreInput = document.getElementById("micro_core");
  const scaleInput = document.getElementById("micro_scale");

  if (caseInput) {
    caseInput.addEventListener("change", function () {
      previewImage(this, "preview_case");
    });
  }

  if (coreInput) {
    coreInput.addEventListener("change", function () {
      previewImage(this, "preview_core");
    });
  }

  if (scaleInput) {
    scaleInput.addEventListener("change", function () {
      previewImage(this, "preview_scale");
    });
  }
});

document.addEventListener("DOMContentLoaded", function () {
  const inputs = [
    { inputId: "micro_case", previewId: "preview_case" },
    { inputId: "micro_core", previewId: "preview_core" },
    { inputId: "micro_scale", previewId: "preview_scale" },
  ];

  inputs.forEach(({ inputId, previewId }) => {
    const input = document.getElementById(inputId);
    const preview = document.getElementById(previewId);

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
      modalImg.src = this.src;
      const modal = new bootstrap.Modal(document.getElementById("imageModal"));
      modal.show();
    });
  });
  // Handle static part image click
  const partImage = document.getElementById("partImage");
  if (partImage) {
    partImage.addEventListener("click", function () {
      showImageInModal(this.src);
    });
  }

  // Shared modal logic
  function showImageInModal(src) {
    const modalImg = document.getElementById("modalImage");
    modalImg.src = src;
    const modal = new bootstrap.Modal(document.getElementById("imageModal"));
    modal.show();
  }
  ["case", "core", "scale"].forEach((type) => {
    const removeBtn = document.getElementById(`remove_${type}`);
    const previewImg = document.getElementById(`preview_${type}`);
    const fileInput = document.getElementById(`micro_${type}`);

    if (removeBtn && previewImg && fileInput) {
      removeBtn.addEventListener("click", () => {
        previewImg.src = "#";
        previewImg.style.display = "none";
        fileInput.value = ""; // Clear file input
      });
    }
  });
});
function updateChartFromInputs() {
  const depthInputs = document.querySelectorAll(".depth-input");
  const pcdInputs = document.querySelectorAll(".pcd-input");
  const depths = [];
  const pcds = [];
  const cutOffVal =
    parseFloat(document.getElementById("cutOffInput")?.value) || 500;

  for (let i = 0; i < depthInputs.length; i++) {
    const depth = parseFloat(depthInputs[i].value);
    const pcd = parseFloat(pcdInputs[i].value);
    if (!isNaN(depth) && !isNaN(pcd)) {
      depths.push(depth);
      pcds.push(pcd);
    }
  }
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
          data: pcds,
          borderColor: "blue",
          backgroundColor: "blue",
          fill: false,
          tension: 0.3,
          pointStyle: "circle",
          pointRadius: 5,
        },
        {
          label: "Cut Off Value",
          data: Array(depths.length).fill(cutOffVal),
          borderColor: "brown",
          backgroundColor: "brown",
          fill: false,
          tension: 0.3,
          pointStyle: "rect",
          pointRadius: 5,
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

function calculateECD() {
  const depthInputs = document.querySelectorAll(".depth-input");
  const pcdInputs = document.querySelectorAll(".pcd-input");
  const cutoffInput = document.getElementById("cutOffInput");
  const cutoff = cutoffInput ? parseFloat(cutoffInput.value) : 500;

  let ecd = null;

  for (let i = 0; i < depthInputs.length; i++) {
    const depth = parseFloat(depthInputs[i].value);
    const pcd = parseFloat(pcdInputs[i].value);

    // ✅ Exact match
    if (!isNaN(depth) && !isNaN(pcd) && pcd === cutoff) {
      ecd = depth;
      break;
    }
  }

  // ✅ Interpolation if no exact match
  if (ecd === null) {
    for (let i = 1; i < depthInputs.length; i++) {
      const depthPrev = parseFloat(depthInputs[i - 1].value);
      const pcdPrev = parseFloat(pcdInputs[i - 1].value);
      const depthCurr = parseFloat(depthInputs[i].value);
      const pcdCurr = parseFloat(pcdInputs[i].value);

      if (
        !isNaN(depthPrev) &&
        !isNaN(pcdPrev) &&
        !isNaN(depthCurr) &&
        !isNaN(pcdCurr)
      ) {
        const crossesUp = pcdPrev < cutoff && pcdCurr > cutoff;
        const crossesDown = pcdPrev > cutoff && pcdCurr < cutoff;

        if (crossesUp || crossesDown) {
          const slope = (pcdCurr - pcdPrev) / (depthCurr - depthPrev);
          const ecdInterpolated = depthPrev + (cutoff - pcdPrev) / slope;
          ecd = ecdInterpolated;
          break;
        }
      }
    }
  }

  const ecdInputs = document.querySelectorAll(
    'input[name="effective_case_depth"]',
  );
  ecdInputs.forEach((input) => {
    input.value = ecd !== null ? ecd.toFixed(2) : "";
  });
}

function updateChartFromInputs() {
  const depthInputs = document.querySelectorAll(".depth-input");
  const pcdInputs = document.querySelectorAll(".pcd-input");
  const cutoffInput = document.getElementById("cutOffInput");
  const cutoff = cutoffInput ? parseFloat(cutoffInput.value) || 500 : 500;

  const depths = [];
  const pcds = [];
  const cutOffLine = [];

  for (let i = 0; i < depthInputs.length; i++) {
    const depth = parseFloat(depthInputs[i].value);
    const pcd = parseFloat(pcdInputs[i].value);

    if (!isNaN(depth) && !isNaN(pcd)) {
      depths.push(depth);
      pcds.push(pcd);
      cutOffLine.push(cutoff);
    }
  }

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
          data: pcds,
          borderColor: "blue",
          backgroundColor: "blue",
          fill: false,
          tension: 0.3,
          pointStyle: "circle",
          pointRadius: 5,
        },
        {
          label: `Cut Off (${cutoff})`,
          data: cutOffLine,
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
      plugins: {
        legend: { display: true },
      },
      scales: {
        x: { title: { display: true, text: "Case Depth (mm)" } },
        y: { title: { display: true, text: "Value" }, min: 200, max: 1000 },
      },
    },
  });
}

document.addEventListener("input", function (e) {
  if (
    e.target.classList.contains("depth-input") ||
    e.target.classList.contains("pcd-input") ||
    e.target.id === "cutOffInput"
  ) {
    calculateECD();
    updateChartFromInputs(); // optional
  }
});
document.getElementById("addDepthRow").addEventListener("click", function () {
  const addRow = document.getElementById("addDepthRowContainer");

  const depthRows = Array.from(
    addRow.parentNode.querySelectorAll(".depth-input"),
  );
  let lastDepth = 0.7;

  if (depthRows.length > 0) {
    const lastInput = depthRows[depthRows.length - 1];
    lastDepth = parseFloat(lastInput.value) || 0.7;
  }

  const newDepth = (lastDepth + 0.1).toFixed(1);
  const sampleIndex = Math.floor(newDepth * 10) + 1;

  const newRow = document.createElement("tr");
  newRow.innerHTML = `
        <td><input type="text" name="depth_${newDepth.replace(
          ".",
          "_",
        )}" value="${newDepth}" class="form-control form-control-sm text-center depth-input"></td>
        <td><input type="text" name="pcd_${newDepth.replace(
          ".",
          "_",
        )}" class="form-control form-control-sm text-center pcd-input"></td>
        <td>S${sampleIndex}</td>
        <td><input type="text" name="s${sampleIndex}" class="form-control form-control-sm text-center"></td>
        <td>R${sampleIndex}</td>
        <td>
            <input type="text" name="r${sampleIndex}" class="form-control form-control-sm text-center input-inline-btn"> <button type="button" class="btn btn-sm btn-danger btn-smaller remove-depth-row">x</button>
        </td>
    `;

  // ✅ Insert the new row above the add button row
  addRow.parentNode.insertBefore(newRow, addRow);

  // ✅ Attach listeners to new inputs
  newRow
    .querySelectorAll('input[name^="s"], input[name^="r"]')
    .forEach((input) => {
      input.addEventListener("input", updateSummaryFromObservations);
    });

  // ✅ Trigger summary update immediately
  updateSummaryFromObservations();

  // Optional: re-run graph and ECD logic
  generateGraph();
  calculateECD();
});

function generateGraph() {
  updateChartFromInputs();
}

// ✅ Remove row logic
document.addEventListener("click", function (e) {
  if (e.target.classList.contains("remove-depth-row")) {
    e.target.closest("tr").remove();
    generateGraph();
    calculateECD();
  }
});

function checkSpecCompliance() {
  // Validate numeric range fields (min-max)
  const rangeFields = document.querySelectorAll("td[data-min][data-max] input");
  rangeFields.forEach((input) => {
    const td = input.closest("td");
    const min = parseFloat(td.dataset.min);
    const max = parseFloat(td.dataset.max);
    const raw = input.value.trim();

    // Match range like "45 - 55"
    const rangeMatch = raw.match(/(\d+\.?\d*)\s*-\s*(\d+\.?\d*)/);
    let isOutOfSpec = false;

    if (rangeMatch) {
      const valMin = parseFloat(rangeMatch[1]);
      const valMax = parseFloat(rangeMatch[2]);
      if (valMin < min || valMax > max) {
        isOutOfSpec = true;
      }
    } else {
      const cleaned = raw.replace(/[^\d.-]/g, "");
      const val = parseFloat(cleaned);
      if (!isNaN(val) && (val < min || val > max)) {
        isOutOfSpec = true;
      }
    }

    input.classList.toggle("is-invalid", isOutOfSpec);
  });

  // Validate exact match spec fields
  const specFields = document.querySelectorAll("td[data-spec] input");
  specFields.forEach((input) => {
    const td = input.closest("td");
    const expected = td.dataset.spec?.trim().toLowerCase();
    const actual = input.value.trim().toLowerCase();

    const isMismatch = expected && actual !== expected;
    input.classList.toggle("is-invalid", isMismatch);
  });
}

// Run on page load
window.addEventListener("load", checkSpecCompliance);

// Re-check on input change
document.querySelectorAll("input").forEach((input) => {
  input.addEventListener("input", checkSpecCompliance);
});

// Chart Render
document.addEventListener("DOMContentLoaded", function () {
  const depths = JSON.parse(document.getElementById("depth-data").textContent);
  const pcdValues = JSON.parse(document.getElementById("pcd-data").textContent);
  const ctx = document.getElementById("caseDepthChart").getContext("2d");
  new Chart(ctx, {
    type: "line",
    data: {
      labels: depths.map(Number),
      datasets: [
        {
          label: "Root Dia",
          data: pcdValues.map(Number),
          borderColor: "blue",
          backgroundColor: "blue",
          fill: false,
        },
        {
          label: "Cut Off Value",
          data: Array(depths.length).fill(500),
          borderColor: "brown",
          backgroundColor: "brown",
          fill: false,
        },
      ],
    },
  });
});
document.getElementById("pdfBtn").addEventListener("click", async function () {
  const { jsPDF } = window.jspdf;
  const pdf = new jsPDF("p", "mm", "a4");
  const reportNo = document.getElementById("mainPage").dataset.reportNo;

  // Replace chart with image
  const chartCanvas = document.getElementById("caseDepthChart");
  const chartImage = chartCanvas.toDataURL("image/png");
  chartCanvas.outerHTML = `<img src="${chartImage}" class="chart-image-style" alt="Case Depth Chart">`;

  // Wait for DOM update
  await new Promise((resolve) => setTimeout(resolve, 100));

  const pageWidth = pdf.internal.pageSize.getWidth();
  const pageHeight = pdf.internal.pageSize.getHeight();
  const margin = 5;

  // MAIN PAGE
  const mainCanvas = await html2canvas(document.getElementById("mainPage"), {
    scale: 3,
    useCORS: true,
    backgroundColor: "#ffffff", // Ensure white background
  });

  pdf.addImage(
    mainCanvas.toDataURL("image/png"),
    "PNG",
    margin,
    margin,
    pageWidth - 2 * margin,
    pageHeight - 2 * margin,
  );

  // MICRO PAGE
  const microCanvas = await html2canvas(document.getElementById("microPage"), {
    scale: 3,
    useCORS: true,
    backgroundColor: "#ffffff",
  });

  let imgWidth = pageWidth - 2 * margin;
  let imgHeight = (microCanvas.height * imgWidth) / microCanvas.width;
  if (imgHeight > pageHeight - 2 * margin) {
    imgHeight = pageHeight - 2 * margin;
    imgWidth = (microCanvas.width * imgHeight) / microCanvas.height;
  }

  pdf.addPage();
  pdf.addImage(
    microCanvas.toDataURL("image/png"),
    "PNG",
    margin,
    margin,
    imgWidth,
    imgHeight,
  );

  pdf.save(`${reportNo}.pdf`);
});

// Print
document.getElementById("printBtn").addEventListener("click", function () {
  const chartImage = document
    .getElementById("caseDepthChart")
    .toDataURL("image/png");
  document.querySelector("#mainPage #caseDepthChart").outerHTML =
    `<img src="${chartImage}" class="chart-image-style" alt="Case Depth Chart">`;
  const printWindow = window.open("", "_blank");
  printWindow.document.write(`
    <html>
      <head>
        <title>Print</title>
        <link rel="stylesheet" href="/static/internal/css/metallurgy/view_report.css">
        <style>
          /* Additional page-specific overrides */
          @page { size: A4; margin: 5mm 8mm; }
          body { margin: 0; padding: 0; }
        </style>
      </head>
      <body>
        <div class="pdf-page">
          ${document.getElementById("mainPage").outerHTML}
        </div>
        <div class="pdf-page">
          ${document.getElementById("microPage").outerHTML}
        </div>
      </body>
    </html>
  `);
  printWindow.document.close();
  printWindow.print();
});

// Excel
document.getElementById("excelBtn").addEventListener("click", function () {
  const chartImage = document
    .getElementById("caseDepthChart")
    .toDataURL("image/png");
  const reportNo = document.getElementById("mainPage").dataset.reportNo;
  fetch(`/report/${reportNo}/export-excel/`, {
    method: "POST",
    headers: {
      "X-CSRFToken": csrftoken,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ chart: chartImage }),
  })
    .then((res) => res.blob())
    .then((blob) => {
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = `Metallurgy_Report_${reportNo}.xlsx`;
      link.click();
    });
});

window.addEventListener("DOMContentLoaded", () => {
  const rangeCells = document.querySelectorAll(
    'tr:has(td[style*="font-weight:bold;"]) + tr td[data-min][data-max]',
  );
  rangeCells.forEach((td) => {
    const min = parseFloat(td.getAttribute("data-min"));
    const max = parseFloat(td.getAttribute("data-max"));

    const rawText = td.textContent.trim();
    const rangeMatch = rawText.match(/(\d+\.?\d*)\s*-\s*(\d+\.?\d*)/);

    let val = null;
    let valMin = null;
    let valMax = null;

    if (rangeMatch) {
      valMin = parseFloat(rangeMatch[1]);
      valMax = parseFloat(rangeMatch[2]);
    } else {
      const cleanedText = rawText.replace(/[^\d.-]/g, "");
      val = parseFloat(cleanedText);
    }

    if (
      (val !== null && (val < min || val > max)) ||
      (valMin !== null && (valMin < min || valMax > max))
    ) {
      td.style.backgroundColor = "#ffe6e6";
      td.style.border = "2px solid red";
      td.title = `Value ${rawText} out of spec range (${min} - ${max})`;
    }
  });

  const specCells = document.querySelectorAll(
    'tr:has(td[style*="font-weight:bold;"]) + tr td[data-spec]',
  );
  specCells.forEach((td) => {
    const expected = td.getAttribute("data-spec")?.trim();
    const actual = td.textContent.trim();

    const normalizedExpected = expected?.toLowerCase();
    const normalizedActual = actual.toLowerCase();

    if (normalizedExpected && normalizedActual !== normalizedExpected) {
      td.style.backgroundColor = "#ffe6e6";
      td.style.border = "2px solid red";
      td.title = `Expected "${expected}", but got "${actual}"`;
    }
  });
});

function applyDispositionHighlight(value) {
  const cell = document.getElementById("dispositionCell");

  // Reset styles
  cell.style.backgroundColor = "";
  cell.style.color = "";
  cell.style.fontWeight = "bold";
  cell.style.textAlign = "center";
  cell.style.border = "none";

  switch (value.trim().toUpperCase()) {
    case "COMPLETED":
      cell.style.backgroundColor = "#198754"; // Bootstrap green
      cell.style.color = "white";
      break;
    case "IN PROGRESS":
      cell.style.backgroundColor = "#0d6efd"; // Bootstrap blue
      cell.style.color = "white";
      break;
    case "HOLD":
      cell.style.backgroundColor = "#ffc107"; // Bootstrap yellow
      cell.style.color = "black";
      break;
  }
}

function updateSummaryFromObservations() {
  // Include both static and dynamic surface/core inputs
  const surfaceInputs = Array.from(document.querySelectorAll("input")).filter(
    (input) => /^surface_\d+$/.test(input.name) || /^s\d+$/.test(input.name),
  );

  const coreInputs = Array.from(document.querySelectorAll("input")).filter(
    (input) => /^core_\d+$/.test(input.name) || /^r\d+$/.test(input.name),
  );

  const getCleanValues = (inputs) =>
    inputs
      .map((input) => {
        const raw = input.value.trim().replace(/[^\d.-]/g, "");
        return parseFloat(raw);
      })
      .filter((val) => !isNaN(val));

  const surfaceValues = getCleanValues(surfaceInputs);
  const coreValues = getCleanValues(coreInputs);

  const surfaceSummary = document.querySelector('input[name="obs_surface"]');
  const coreSummary = document.querySelector('input[name="obs_core"]');

  if (surfaceValues.length && surfaceSummary) {
    surfaceSummary.value = `${Math.min(...surfaceValues)} - ${Math.max(
      ...surfaceValues,
    )}`;
  }

  if (coreValues.length && coreSummary) {
    coreSummary.value = `${Math.min(...coreValues)} - ${Math.max(
      ...coreValues,
    )}`;
  }

  // ✅ Trigger spec validation
  if (typeof checkSpecCompliance === "function") {
    checkSpecCompliance();
  }
}

function enableLiveSummaryUpdate() {
  const inputs = Array.from(document.querySelectorAll("input")).filter(
    (input) =>
      /^surface_\d+$/.test(input.name) ||
      /^core_\d+$/.test(input.name) ||
      /^s\d+$/.test(input.name) ||
      /^r\d+$/.test(input.name),
  );

  inputs.forEach((input) => {
    input.removeEventListener("input", updateSummaryFromObservations); // avoid duplicates
    input.addEventListener("input", updateSummaryFromObservations);
  });
}

window.addEventListener("DOMContentLoaded", () => {
  setTimeout(() => {
    updateSummaryFromObservations();
    enableLiveSummaryUpdate();
  }, 100);
});

// Prevent form submission on Enter key and move to next field
document
  .querySelectorAll("input, textarea, select")
  .forEach(function (element) {
    element.addEventListener("keydown", function (e) {
      if (e.key === "Enter") {
        e.preventDefault(); // Prevent form submission

        // Get all form elements
        const formElements = Array.from(
          document.querySelectorAll("input, textarea, select, button"),
        );
        const currentIndex = formElements.indexOf(this);

        // Find the next focusable element
        if (currentIndex > -1 && currentIndex < formElements.length - 1) {
          const nextElement = formElements[currentIndex + 1];

          // Skip file inputs and buttons (except the submit button)
          if (
            nextElement.type === "file" ||
            (nextElement.tagName === "BUTTON" && nextElement.type !== "submit")
          ) {
            // Find the next non-file input element
            for (let i = currentIndex + 2; i < formElements.length; i++) {
              if (
                formElements[i].type !== "file" &&
                !(
                  formElements[i].tagName === "BUTTON" &&
                  formElements[i].type !== "submit"
                )
              ) {
                formElements[i].focus();
                break;
              }
            }
          } else {
            nextElement.focus();
          }
        }
      }
    });
  });

document.addEventListener("DOMContentLoaded", function () {
  const submitBtn = document.getElementById("submitReport");
  const form = document.querySelector("form");

  if (submitBtn && form) {
    submitBtn.addEventListener("click", function () {
      Swal.fire({
        title: "Are you sure?",
        text: "Do you want to save the changes?",
        icon: "warning",
        showCancelButton: true,
        confirmButtonText: "Yes, save it",
        cancelButtonText: "Cancel",
        reverseButtons: true,
      }).then((result) => {
        if (result.isConfirmed) {
          form.submit();
        }
      });
    });
  }
  // Prevent Enter key from submitting the form
  form.addEventListener("keydown", function (e) {
    if (e.key === "Enter") {
      e.preventDefault();
    }
  });
});

document.addEventListener("DOMContentLoaded", function () {
  const verifyBtn = document.getElementById("verifyBtn");
  const approveBtn = document.getElementById("approveBtn");

  if (verifyBtn) {
    verifyBtn.addEventListener("click", function () {
      const reportNo = this.dataset.report;
      verifyTicket(reportNo);
    });
  }

  if (approveBtn) {
    approveBtn.addEventListener("click", function () {
      const reportNo = this.dataset.report;
      approveTicket(reportNo);
    });
  }
});

function verifyTicket(reportNo) {
  fetch(`/metallurgy/verify/${reportNo}/`, {
    method: "POST",
    headers: {
      "X-CSRFToken": "{{ csrf_token }}",
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ action: "verify" }),
  })
    .then((res) => res.json())
    .then((data) => {
      if (data.status === "success") {
        document.getElementById("verifiedBy").innerHTML =
          `<span>Verified by ${data.verified_by}</span>`;
      } else {
        alert("Verification failed");
      }
    });
}

function approveTicket(reportNo) {
  fetch(`/metallurgy/approve/${reportNo}/`, {
    method: "POST",
    headers: {
      "X-CSRFToken": "{{ csrf_token }}",
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ action: "approve" }),
  })
    .then((res) => res.json())
    .then((data) => {
      if (data.status === "success") {
        document.getElementById("approvedBy").innerHTML =
          `<span>Approved by ${data.approved_by}</span>`;
      } else {
        alert("Approval failed");
      }
    });
}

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

// Attach listeners after DOM is ready
document.addEventListener("DOMContentLoaded", function () {
  const caseInput = document.getElementById("micro_case");
  const coreInput = document.getElementById("micro_core");
  const scaleInput = document.getElementById("micro_scale");

  if (caseInput) {
    caseInput.addEventListener("change", function () {
      previewImage(this, "preview_case");
    });
  }

  if (coreInput) {
    coreInput.addEventListener("change", function () {
      previewImage(this, "preview_core");
    });
  }

  if (scaleInput) {
    scaleInput.addEventListener("change", function () {
      previewImage(this, "preview_scale");
    });
  }
});

document.addEventListener("DOMContentLoaded", function () {
  const inputs = [
    { inputId: "micro_case", previewId: "preview_case" },
    { inputId: "micro_core", previewId: "preview_core" },
    { inputId: "micro_scale", previewId: "preview_scale" },
  ];

  inputs.forEach(({ inputId, previewId }) => {
    const input = document.getElementById(inputId);
    const preview = document.getElementById(previewId);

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
      modalImg.src = this.src;
      const modal = new bootstrap.Modal(document.getElementById("imageModal"));
      modal.show();
    });
  });
  // Handle static part image click
  const partImage = document.getElementById("partImage");
  if (partImage) {
    partImage.addEventListener("click", function () {
      showImageInModal(this.src);
    });
  }

  // Shared modal logic
  function showImageInModal(src) {
    const modalImg = document.getElementById("modalImage");
    modalImg.src = src;
    const modal = new bootstrap.Modal(document.getElementById("imageModal"));
    modal.show();
  }
  ["case", "core", "scale"].forEach((type) => {
    const removeBtn = document.getElementById(`remove_${type}`);
    const previewImg = document.getElementById(`preview_${type}`);
    const fileInput = document.getElementById(`micro_${type}`);

    if (removeBtn && previewImg && fileInput) {
      removeBtn.addEventListener("click", () => {
        previewImg.src = "#";
        previewImg.style.display = "none";
        fileInput.value = ""; // Clear file input
      });
    }
  });
});
function updateChartFromInputs() {
  const depthInputs = document.querySelectorAll(".depth-input");
  const pcdInputs = document.querySelectorAll(".pcd-input");
  const depths = [];
  const pcds = [];
  const cutOffVal =
    parseFloat(document.getElementById("cutOffInput")?.value) || 500;

  for (let i = 0; i < depthInputs.length; i++) {
    const depth = parseFloat(depthInputs[i].value);
    const pcd = parseFloat(pcdInputs[i].value);
    if (!isNaN(depth) && !isNaN(pcd)) {
      depths.push(depth);
      pcds.push(pcd);
    }
  }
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
          data: pcds,
          borderColor: "blue",
          backgroundColor: "blue",
          fill: false,
          tension: 0.3,
          pointStyle: "circle",
          pointRadius: 5,
        },
        {
          label: "Cut Off Value",
          data: Array(depths.length).fill(cutOffVal),
          borderColor: "brown",
          backgroundColor: "brown",
          fill: false,
          tension: 0.3,
          pointStyle: "rect",
          pointRadius: 5,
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

function calculateECD() {
  const depthInputs = document.querySelectorAll(".depth-input");
  const pcdInputs = document.querySelectorAll(".pcd-input");
  const cutoffInput = document.getElementById("cutOffInput");
  const cutoff = cutoffInput ? parseFloat(cutoffInput.value) : 500;

  let ecd = null;

  for (let i = 0; i < depthInputs.length; i++) {
    const depth = parseFloat(depthInputs[i].value);
    const pcd = parseFloat(pcdInputs[i].value);

    // ✅ Exact match
    if (!isNaN(depth) && !isNaN(pcd) && pcd === cutoff) {
      ecd = depth;
      break;
    }
  }

  // ✅ Interpolation if no exact match
  if (ecd === null) {
    for (let i = 1; i < depthInputs.length; i++) {
      const depthPrev = parseFloat(depthInputs[i - 1].value);
      const pcdPrev = parseFloat(pcdInputs[i - 1].value);
      const depthCurr = parseFloat(depthInputs[i].value);
      const pcdCurr = parseFloat(pcdInputs[i].value);

      if (
        !isNaN(depthPrev) &&
        !isNaN(pcdPrev) &&
        !isNaN(depthCurr) &&
        !isNaN(pcdCurr)
      ) {
        const crossesUp = pcdPrev < cutoff && pcdCurr > cutoff;
        const crossesDown = pcdPrev > cutoff && pcdCurr < cutoff;

        if (crossesUp || crossesDown) {
          const slope = (pcdCurr - pcdPrev) / (depthCurr - depthPrev);
          const ecdInterpolated = depthPrev + (cutoff - pcdPrev) / slope;
          ecd = ecdInterpolated;
          break;
        }
      }
    }
  }

  const ecdInputs = document.querySelectorAll(
    'input[name="effective_case_depth"]',
  );
  ecdInputs.forEach((input) => {
    input.value = ecd !== null ? ecd.toFixed(2) : "";
  });
}

function updateChartFromInputs() {
  const depthInputs = document.querySelectorAll(".depth-input");
  const pcdInputs = document.querySelectorAll(".pcd-input");
  const cutoffInput = document.getElementById("cutOffInput");
  const cutoff = cutoffInput ? parseFloat(cutoffInput.value) || 500 : 500;

  const depths = [];
  const pcds = [];
  const cutOffLine = [];

  for (let i = 0; i < depthInputs.length; i++) {
    const depth = parseFloat(depthInputs[i].value);
    const pcd = parseFloat(pcdInputs[i].value);

    if (!isNaN(depth) && !isNaN(pcd)) {
      depths.push(depth);
      pcds.push(pcd);
      cutOffLine.push(cutoff);
    }
  }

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
          data: pcds,
          borderColor: "blue",
          backgroundColor: "blue",
          fill: false,
          tension: 0.3,
          pointStyle: "circle",
          pointRadius: 5,
        },
        {
          label: `Cut Off (${cutoff})`,
          data: cutOffLine,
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
      plugins: {
        legend: { display: true },
      },
      scales: {
        x: { title: { display: true, text: "Case Depth (mm)" } },
        y: { title: { display: true, text: "Value" }, min: 200, max: 1000 },
      },
    },
  });
}

document.addEventListener("input", function (e) {
  if (
    e.target.classList.contains("depth-input") ||
    e.target.classList.contains("pcd-input") ||
    e.target.id === "cutOffInput"
  ) {
    calculateECD();
    updateChartFromInputs(); // optional
  }
});
document.getElementById("addDepthRow").addEventListener("click", function () {
  const addRow = document.getElementById("addDepthRowContainer");

  const depthRows = Array.from(
    addRow.parentNode.querySelectorAll(".depth-input"),
  );
  let lastDepth = 0.7;

  if (depthRows.length > 0) {
    const lastInput = depthRows[depthRows.length - 1];
    lastDepth = parseFloat(lastInput.value) || 0.7;
  }

  const newDepth = (lastDepth + 0.1).toFixed(1);
  const sampleIndex = Math.floor(newDepth * 10) + 1;

  const newRow = document.createElement("tr");
  newRow.innerHTML = `
        <td><input type="text" name="depth_${newDepth.replace(".", "_")}" value="${newDepth}" class="form-control form-control-sm text-center depth-input"></td>
        <td><input type="text" name="pcd_${newDepth.replace(".", "_")}" class="form-control form-control-sm text-center pcd-input"></td>
        <td>S${sampleIndex}</td>
        <td><input type="text" name="s${sampleIndex}" class="form-control form-control-sm text-center"></td>
        <td>R${sampleIndex}</td>
        <td>
            <input type="text" name="r${sampleIndex}" class="form-control form-control-sm text-center input-inline-btn">
            <button type="button" class="btn btn-sm btn-danger btn-smaller remove-depth-row">x</button>
        </td>
    `;

  // ✅ Insert the new row above the add button row
  addRow.parentNode.insertBefore(newRow, addRow);

  // ✅ Attach listeners to new inputs
  newRow
    .querySelectorAll('input[name^="s"], input[name^="r"]')
    .forEach((input) => {
      input.addEventListener("input", updateSummaryFromObservations);
    });

  // ✅ Trigger summary update immediately
  updateSummaryFromObservations();

  // Optional: re-run graph and ECD logic
  generateGraph();
  calculateECD();
});

// ✅ Remove row logic
document.addEventListener("click", function (e) {
  if (e.target.classList.contains("remove-depth-row")) {
    e.target.closest("tr").remove();
    generateGraph();
    calculateECD();
  }
});

function checkSpecCompliance() {
  // Validate numeric range fields (min-max)
  const rangeFields = document.querySelectorAll("td[data-min][data-max] input");
  rangeFields.forEach((input) => {
    const td = input.closest("td");
    const min = parseFloat(td.dataset.min);
    const max = parseFloat(td.dataset.max);
    const raw = input.value.trim();

    // Match range like "45 - 55"
    const rangeMatch = raw.match(/(\d+\.?\d*)\s*-\s*(\d+\.?\d*)/);
    let isOutOfSpec = false;

    if (rangeMatch) {
      const valMin = parseFloat(rangeMatch[1]);
      const valMax = parseFloat(rangeMatch[2]);
      if (valMin < min || valMax > max) {
        isOutOfSpec = true;
      }
    } else {
      const cleaned = raw.replace(/[^\d.-]/g, "");
      const val = parseFloat(cleaned);
      if (!isNaN(val) && (val < min || val > max)) {
        isOutOfSpec = true;
      }
    }

    input.classList.toggle("is-invalid", isOutOfSpec);
  });

  // Validate exact match spec fields
  const specFields = document.querySelectorAll("td[data-spec] input");
  specFields.forEach((input) => {
    const td = input.closest("td");
    const expected = td.dataset.spec?.trim().toLowerCase();
    const actual = input.value.trim().toLowerCase();

    const isMismatch = expected && actual !== expected;
    input.classList.toggle("is-invalid", isMismatch);
  });
}

// Run on page load
window.addEventListener("load", checkSpecCompliance);

// Re-check on input change
document.querySelectorAll("input").forEach((input) => {
  input.addEventListener("input", checkSpecCompliance);
});

// Chart Render
document.addEventListener("DOMContentLoaded", function () {
  const depths = JSON.parse(document.getElementById("depth-data").textContent);
  const pcdValues = JSON.parse(document.getElementById("pcd-data").textContent);
  const ctx = document.getElementById("caseDepthChart").getContext("2d");
  new Chart(ctx, {
    type: "line",
    data: {
      labels: depths.map(Number),
      datasets: [
        {
          label: "Root Dia",
          data: pcdValues.map(Number),
          borderColor: "blue",
          backgroundColor: "blue",
          fill: false,
        },
        {
          label: "Cut Off Value",
          data: Array(depths.length).fill(500),
          borderColor: "brown",
          backgroundColor: "brown",
          fill: false,
        },
      ],
    },
  });
});
document.getElementById("pdfBtn").addEventListener("click", async function () {
  const pdfHideElements = document.querySelectorAll(".pdf-hide");
  pdfHideElements.forEach((el) => (el.style.display = "none"));
  const { jsPDF } = window.jspdf;
  const pdf = new jsPDF("p", "mm", "a4");
  const reportNo = "{{ report.ticket.report_register_no }}";

  // Replace chart with image
  const chartCanvas = document.getElementById("caseDepthChart");
  const chartImage = chartCanvas.toDataURL("image/png");
  chartCanvas.outerHTML = `<img src="${chartImage}" class="chart-image-style">`;

  // Wait for DOM update
  await new Promise((resolve) => setTimeout(resolve, 100));

  const pageWidth = pdf.internal.pageSize.getWidth();
  const pageHeight = pdf.internal.pageSize.getHeight();
  const margin = 5;

  // MAIN PAGE
  const mainCanvas = await html2canvas(document.getElementById("mainPage"), {
    scale: 3,
    useCORS: true,
    backgroundColor: "#ffffff", // Ensure white background
  });

  pdf.addImage(
    mainCanvas.toDataURL("image/png"),
    "PNG",
    margin,
    margin,
    pageWidth - 2 * margin,
    pageHeight - 2 * margin,
  );

  // MICRO PAGE
  const microCanvas = await html2canvas(document.getElementById("microPage"), {
    scale: 3,
    useCORS: true,
    backgroundColor: "#ffffff",
  });

  let imgWidth = pageWidth - 2 * margin;
  let imgHeight = (microCanvas.height * imgWidth) / microCanvas.width;
  if (imgHeight > pageHeight - 2 * margin) {
    imgHeight = pageHeight - 2 * margin;
    imgWidth = (microCanvas.width * imgHeight) / microCanvas.height;
  }

  pdf.addPage();
  pdf.addImage(
    microCanvas.toDataURL("image/png"),
    "PNG",
    margin,
    margin,
    imgWidth,
    imgHeight,
  );

  pdf.save(`${reportNo}.pdf`);
  pdfHideElements.forEach((el) => (el.style.display = ""));
});

// Print
document.getElementById("printBtn").addEventListener("click", function () {
  const chartImage = document
    .getElementById("caseDepthChart")
    .toDataURL("image/png");
  document.querySelector("#mainPage #caseDepthChart").outerHTML =
    `<img src="${chartImage}" class="chart-image-style">`;
  const printWindow = window.open("", "_blank");
  printWindow.document.write(`
                <html>
                    <head>
                        <title>Print</title>
                        <link rel="stylesheet" href="{% static 'internal/css/metallurgy/metallurgy_operator.css' %}">
                            <style>
            /* ✅ Header Centering */
                                h1, h2, h3, .header, .main-header, .page-title {
                                    text - align: center;
                                margin: 0;
                                padding: 2px 0;
            }
                                /* ✅ A4 Page with Small Margin (like your screenshot) */
                                @page {
                                    size: A4;
                                margin: 5mm 8mm;  /* top-bottom 5mm, left-right 8mm */
            }
                                body {
                                    font - family: Arial, sans-serif;
                                font-size: 12px;
                                margin: 0;
                                padding: 0;
            }
                                /* ✅ Fit inside page exactly */
                                .pdf-page {
                                    width: 100%;
                                max-width: 185mm;   /* inside A4 safe zone */
                                margin: auto;
                                padding: 0;
                                page-break-inside: avoid;
            }
                                /* ✅ Tables look aligned & fit page */
                                table {
                                    width: 100%;
                                border-collapse: collapse;
                                font-size: 11px;
                                table-layout: fixed;
                                word-wrap: break-word;
            }
                                table th, table td {
                                    border: 1px solid #000;
                                padding: 4px;
                                text-align: center;
            }
                                /* ✅ Chart scaling & centering */
                                img, canvas {
                                    max - width: 100%;
                                height: auto;
                                display: block;
                                margin: 8px auto;
            }
                            </style>
                    </head>
                    <body>
                        <div class="pdf-page">
                            ${document.getElementById("mainPage").outerHTML}
                        </div>
                        <div class="pdf-page">
                            ${document.getElementById("microPage").outerHTML}
                        </div>
                    </body>
                </html>
                `);
  printWindow.document.close();
  printWindow.print();
});

// Excel
document.getElementById("excelBtn").addEventListener("click", function () {
  const chartImage = document
    .getElementById("caseDepthChart")
    .toDataURL("image/png");
  fetch(
    "{% url 'export_metallurgy_excel' report.ticket.report_register_no %}",
    {
      method: "POST",
      headers: {
        "X-CSRFToken": "{{ csrf_token }}",
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ chart: chartImage }),
    },
  )
    .then((res) => res.blob())
    .then((blob) => {
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = `Metallurgy_Report_{{ report.ticket.report_register_no }}.xlsx`;
      link.click();
    });
});

window.addEventListener("DOMContentLoaded", () => {
  const rangeCells = document.querySelectorAll(
    'tr:has(td[style*="font-weight:bold;"]) + tr td[data-min][data-max]',
  );
  rangeCells.forEach((td) => {
    const min = parseFloat(td.getAttribute("data-min"));
    const max = parseFloat(td.getAttribute("data-max"));

    const rawText = td.textContent.trim();
    const rangeMatch = rawText.match(/(\d+\.?\d*)\s*-\s*(\d+\.?\d*)/);

    let val = null;
    let valMin = null;
    let valMax = null;

    if (rangeMatch) {
      valMin = parseFloat(rangeMatch[1]);
      valMax = parseFloat(rangeMatch[2]);
    } else {
      const cleanedText = rawText.replace(/[^\d.-]/g, "");
      val = parseFloat(cleanedText);
    }

    if (
      (val !== null && (val < min || val > max)) ||
      (valMin !== null && (valMin < min || valMax > max))
    ) {
      td.style.backgroundColor = "#ffe6e6";
      td.style.border = "2px solid red";
      td.title = `Value ${rawText} out of spec range (${min} - ${max})`;
    }
  });

  const specCells = document.querySelectorAll(
    'tr:has(td[style*="font-weight:bold;"]) + tr td[data-spec]',
  );
  specCells.forEach((td) => {
    const expected = td.getAttribute("data-spec")?.trim();
    const actual = td.textContent.trim();

    const normalizedExpected = expected?.toLowerCase();
    const normalizedActual = actual.toLowerCase();

    if (normalizedExpected && normalizedActual !== normalizedExpected) {
      td.style.backgroundColor = "#ffe6e6";
      td.style.border = "2px solid red";
      td.title = `Expected "${expected}", but got "${actual}"`;
    }
  });
});

function applyDispositionHighlight(value) {
  const cell = document.getElementById("dispositionCell");

  // Reset styles
  cell.style.backgroundColor = "";
  cell.style.color = "";
  cell.style.fontWeight = "bold";
  cell.style.textAlign = "center";
  cell.style.border = "none";

  switch (value.trim().toUpperCase()) {
    case "COMPLETED":
      cell.style.backgroundColor = "#198754"; // Bootstrap green
      cell.style.color = "white";
      break;
    case "IN PROGRESS":
      cell.style.backgroundColor = "#0d6efd"; // Bootstrap blue
      cell.style.color = "white";
      break;
    case "HOLD":
      cell.style.backgroundColor = "#ffc107"; // Bootstrap yellow
      cell.style.color = "black";
      break;
  }
}

function updateSummaryFromObservations() {
  // Include both static and dynamic surface/core inputs
  const surfaceInputs = Array.from(document.querySelectorAll("input")).filter(
    (input) => /^surface_\d+$/.test(input.name) || /^s\d+$/.test(input.name),
  );

  const coreInputs = Array.from(document.querySelectorAll("input")).filter(
    (input) => /^core_\d+$/.test(input.name) || /^r\d+$/.test(input.name),
  );

  const getCleanValues = (inputs) =>
    inputs
      .map((input) => {
        const raw = input.value.trim().replace(/[^\d.-]/g, "");
        return parseFloat(raw);
      })
      .filter((val) => !isNaN(val));

  const surfaceValues = getCleanValues(surfaceInputs);
  const coreValues = getCleanValues(coreInputs);

  const surfaceSummary = document.querySelector('input[name="obs_surface"]');
  const coreSummary = document.querySelector('input[name="obs_core"]');

  if (surfaceValues.length && surfaceSummary) {
    surfaceSummary.value = `${Math.min(...surfaceValues)} - ${Math.max(...surfaceValues)}`;
  }

  if (coreValues.length && coreSummary) {
    coreSummary.value = `${Math.min(...coreValues)} - ${Math.max(...coreValues)}`;
  }

  // ✅ Trigger spec validation
  if (typeof checkSpecCompliance === "function") {
    checkSpecCompliance();
  }
}

function enableLiveSummaryUpdate() {
  const inputs = Array.from(document.querySelectorAll("input")).filter(
    (input) =>
      /^surface_\d+$/.test(input.name) ||
      /^core_\d+$/.test(input.name) ||
      /^s\d+$/.test(input.name) ||
      /^r\d+$/.test(input.name),
  );

  inputs.forEach((input) => {
    input.removeEventListener("input", updateSummaryFromObservations); // avoid duplicates
    input.addEventListener("input", updateSummaryFromObservations);
  });
}

window.addEventListener("DOMContentLoaded", () => {
  setTimeout(() => {
    updateSummaryFromObservations();
    enableLiveSummaryUpdate();
  }, 100);
});

// Prevent form submission on Enter key and move to next field
document
  .querySelectorAll("input, textarea, select")
  .forEach(function (element) {
    element.addEventListener("keydown", function (e) {
      if (e.key === "Enter") {
        e.preventDefault(); // Prevent form submission

        // Get all form elements
        const formElements = Array.from(
          document.querySelectorAll("input, textarea, select, button"),
        );
        const currentIndex = formElements.indexOf(this);

        // Find the next focusable element
        if (currentIndex > -1 && currentIndex < formElements.length - 1) {
          const nextElement = formElements[currentIndex + 1];

          // Skip file inputs and buttons (except the submit button)
          if (
            nextElement.type === "file" ||
            (nextElement.tagName === "BUTTON" && nextElement.type !== "submit")
          ) {
            // Find the next non-file input element
            for (let i = currentIndex + 2; i < formElements.length; i++) {
              if (
                formElements[i].type !== "file" &&
                !(
                  formElements[i].tagName === "BUTTON" &&
                  formElements[i].type !== "submit"
                )
              ) {
                formElements[i].focus();
                break;
              }
            }
          } else {
            nextElement.focus();
          }
        }
      }
    });
  });

document.addEventListener("DOMContentLoaded", function () {
  const submitBtn = document.getElementById("submitReport");
  const form = document.querySelector("form");

  if (submitBtn && form) {
    submitBtn.addEventListener("click", function () {
      Swal.fire({
        title: "Are you sure?",
        text: "Do you want to save the changes?",
        icon: "warning",
        showCancelButton: true,
        confirmButtonText: "Yes, save it",
        cancelButtonText: "Cancel",
        reverseButtons: true,
      }).then((result) => {
        if (result.isConfirmed) {
          form.submit();
        }
      });
    });
  }
  // Prevent Enter key from submitting the form
  form.addEventListener("keydown", function (e) {
    if (e.key === "Enter") {
      e.preventDefault();
    }
  });
});
