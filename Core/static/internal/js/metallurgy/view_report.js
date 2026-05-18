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

const viewReportCsrfToken = getCookie("csrftoken");
const reportNo = document.getElementById("mainPage")?.dataset.reportNo || "";

function readMetallurgyAjaxUrls() {
  const el = document.getElementById("metallurgy-ajax-urls");
  if (!el || !el.textContent) {
    return null;
  }
  try {
    return JSON.parse(el.textContent);
  } catch {
    return null;
  }
}

function verifyTicket(reportNo, approvalUserId) {
  const urls = readMetallurgyAjaxUrls();
  const url =
    urls?.verify || `/core/metallurgy/verify/${encodeURIComponent(reportNo)}/`;
  return fetch(url, {
    method: "POST",
    headers: {
      "X-CSRFToken": viewReportCsrfToken,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      action: "verify",
      approval_user_id: approvalUserId || "",
    }),
  })
    .then((res) => {
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return res.json();
    })
    .then((data) => {
      if (data.status === "success") {
        document.getElementById("verifiedBy").innerHTML =
          `<span>Verified by ${data.verified_by}</span>`;
        Swal.fire("Verified", "Report verified successfully.", "success");
      } else {
        Swal.fire("Failed", data.message || "Verification failed.", "error");
      }
    })
    .catch(() => {
      Swal.fire("Error", "Unable to verify report.", "error");
    });
}

function approveTicket(reportNo, approvalUserId) {
  const urls = readMetallurgyAjaxUrls();
  const url =
    urls?.approve ||
    `/core/metallurgy/approve/${encodeURIComponent(reportNo)}/`;
  return fetch(url, {
    method: "POST",
    headers: {
      "X-CSRFToken": viewReportCsrfToken,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      action: "approve",
      approval_user_id: approvalUserId || "",
    }),
  })
    .then((res) => {
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return res.json();
    })
    .then((data) => {
      if (data.status === "success") {
        document.getElementById("approvedBy").innerHTML =
          `<span>Approved by ${data.approved_by}</span>`;
        Swal.fire("Approved", "Report approved successfully.", "success");
      } else {
        Swal.fire("Failed", data.message || "Approval failed.", "error");
      }
    })
    .catch(() => {
      Swal.fire("Error", "Unable to approve report.", "error");
    });
}

document.addEventListener("DOMContentLoaded", function () {
  const verifyBtn = document.getElementById("verifyBtn");
  const approveBtn = document.getElementById("approveBtn");
  const verifyUserSelect = document.getElementById("verifyUserSelect");
  const approveUserSelect = document.getElementById("approveUserSelect");

  if (verifyBtn) {
    verifyBtn.addEventListener("click", function () {
      const selectedUserId = verifyUserSelect?.value || "";
      if (!selectedUserId) {
        Swal.fire(
          "Select User",
          "Please select a user for verification.",
          "warning",
        );
        return;
      }
      Swal.fire({
        title: "Are you sure?",
        text: "Do you want to verify this ticket?",
        icon: "question",
        showCancelButton: true,
        confirmButtonText: "Yes, Verify",
        cancelButtonText: "Cancel",
        confirmButtonColor: "#198754",
      }).then((result) => {
        if (result.isConfirmed) {
          verifyTicket(reportNo, selectedUserId);
        }
      });
    });
  }

  if (approveBtn) {
    approveBtn.addEventListener("click", function () {
      const selectedUserId = approveUserSelect?.value || "";
      if (!selectedUserId) {
        Swal.fire(
          "Select User",
          "Please select a user for approval.",
          "warning",
        );
        return;
      }
      Swal.fire({
        title: "Are you sure?",
        text: "Do you want to approve this ticket?",
        icon: "warning",
        showCancelButton: true,
        confirmButtonText: "Yes, Approve",
        cancelButtonText: "Cancel",
        confirmButtonColor: "#0d6efd",
      }).then((result) => {
        if (result.isConfirmed) {
          approveTicket(reportNo, selectedUserId);
        }
      });
    });
  }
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

document.addEventListener("DOMContentLoaded", function () {
  ["micro_case", "micro_core", "micro_scale", "micro_nmtp"].forEach((id) => {
    const input = document.getElementById(id);
    if (input) {
      input.addEventListener("change", function () {
        previewImage(this, `preview_${id.split("_")[1]}`);
      });
    }
  });
});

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
        };
        reader.readAsDataURL(file);
      }
    });
  });

  const modalEl =
    document.getElementById("imageModalEditable") ||
    document.getElementById("imageModalReadonly");
  const bootstrapModal = modalEl ? new bootstrap.Modal(modalEl) : null;

  function showImageInModal(src) {
    if (
      !src ||
      src === "#" ||
      src.trim() === "" ||
      src === window.location.href
    )
      return;
    const modalImg = document.getElementById("modalImage");
    if (!modalImg || !bootstrapModal) return;
    modalImg.src = src;
    bootstrapModal.show();
  }

  document.querySelectorAll(".micro-photo-img").forEach((img) => {
    img.style.cursor = "pointer";
    img.addEventListener("click", function () {
      showImageInModal(this.getAttribute("src") || "");
    });
  });

  const partImage = document.getElementById("partImage");
  if (partImage) {
    partImage.addEventListener("click", function () {
      showImageInModal(this.getAttribute("src") || "");
    });
  }

  ["case", "core", "scale", "nmtp"].forEach((type) => {
    const removeBtn = document.getElementById(`remove_${type}`);
    const previewImg = document.getElementById(`preview_${type}`);
    const fileInput = document.getElementById(`micro_${type}`);
    if (removeBtn && previewImg && fileInput) {
      removeBtn.addEventListener("click", () => {
        previewImg.src = "#";
        previewImg.style.display = "none";
        fileInput.value = "";
      });
    }
  });
});

function updateChartFromInputs() {
  if (document.querySelector(".observation-table")) return;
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
  const chartEl = document.getElementById("caseDepthChart");
  if (!chartEl) return;
  const ctx = chartEl.getContext("2d");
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
          label: `Cut Off (${cutOffVal})`,
          data: Array(depths.length).fill(cutOffVal),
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

function calculateECD() {
  if (document.querySelector(".observation-table")) return;
  const depthInputs = document.querySelectorAll(".depth-input");
  const pcdInputs = document.querySelectorAll(".pcd-input");
  const cutoff =
    parseFloat(document.getElementById("cutOffInput")?.value) || 500;
  let ecd = null;
  for (let i = 0; i < depthInputs.length; i++) {
    const depth = parseFloat(depthInputs[i].value);
    const pcd = parseFloat(pcdInputs[i].value);
    if (!isNaN(depth) && !isNaN(pcd) && pcd === cutoff) {
      ecd = depth;
      break;
    }
  }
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
          ecd = depthPrev + (cutoff - pcdPrev) / slope;
          break;
        }
      }
    }
  }
  document
    .querySelectorAll('input[name="effective_case_depth"]')
    .forEach((input) => {
      input.value = ecd !== null ? ecd.toFixed(2) : "";
    });
}

function generateLegacyGraph() {
  updateChartFromInputs();
}

document.addEventListener("input", function (e) {
  if (
    !e.target.classList.contains("depth-input") &&
    !e.target.classList.contains("pcd-input") &&
    e.target.id !== "cutOffInput"
  ) {
    return;
  }
  if (document.querySelector(".observation-table")) return;
  calculateECD();
  updateChartFromInputs();
});

const addDepthRowBtn = document.getElementById("addDepthRow");
if (addDepthRowBtn && !document.querySelector(".observation-table")) {
  addDepthRowBtn.addEventListener("click", function () {
    const addRow = document.getElementById("addDepthRowContainer");
    if (!addRow) return;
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
      <td><input type="text" name="r${sampleIndex}" class="form-control form-control-sm text-center input-inline-btn"><button type="button" class="btn btn-sm btn-danger btn-smaller remove-depth-row">x</button></td>
    `;
    addRow.parentNode.insertBefore(newRow, addRow);
    newRow
      .querySelectorAll('input[name^="s"], input[name^="r"]')
      .forEach((input) => {
        input.addEventListener("input", updateSummaryFromObservations);
      });
    updateSummaryFromObservations();
    generateLegacyGraph();
    calculateECD();
  });
}

document.addEventListener("click", function (e) {
  if (!e.target.classList.contains("remove-depth-row")) return;
  if (document.querySelector(".observation-table")) return;
  const row = e.target.closest("tr");
  if (row) row.remove();
  generateLegacyGraph();
  calculateECD();
});

function getNumericValues(text) {
  const matches = text.match(/-?\d+(?:\.\d+)?/g);
  if (!matches) return [];
  return matches.map((value) => parseFloat(value)).filter((num) => !isNaN(num));
}

function isValueOutOfRange(raw, min, max) {
  if (!raw) return false;
  const rangeMatch = raw.match(/(-?\d+(?:\.\d+)?)\s*-\s*(-?\d+(?:\.\d+)?)/);
  if (rangeMatch) {
    const valMin = parseFloat(rangeMatch[1]);
    const valMax = parseFloat(rangeMatch[2]);
    return valMin < min || valMax > max;
  }
  const values = getNumericValues(raw);
  return values.some((val) => val < min || val > max);
}

function toggleSpecHighlight(element, condition) {
  element.classList.toggle("table-danger", condition);
  element.classList.toggle("text-white", condition);
}

function checkSpecCompliance() {
  document.querySelectorAll("td[data-min][data-max]").forEach((td) => {
    const min = parseFloat(td.dataset.min);
    const max = parseFloat(td.dataset.max);
    if (Number.isNaN(min) || Number.isNaN(max)) return;
    const raw = td.textContent.trim();
    const isOutOfSpec = isValueOutOfRange(raw, min, max);
    toggleSpecHighlight(td, isOutOfSpec);
    const input = td.querySelector("input");
    if (input) {
      input.classList.toggle("is-invalid", isOutOfSpec);
    }
  });

  document.querySelectorAll("td[data-spec]").forEach((td) => {
    const expected = td.dataset.spec?.trim().toLowerCase();
    const actual = td.textContent.trim().toLowerCase();
    const isOutOfSpec = expected && actual !== expected;
    toggleSpecHighlight(td, isOutOfSpec);
    const input = td.querySelector("input");
    if (input) {
      input.classList.toggle("is-invalid", isOutOfSpec);
    }
  });
}
window.addEventListener("load", checkSpecCompliance);
document
  .querySelectorAll("input")
  .forEach((input) => input.addEventListener("input", checkSpecCompliance));

// Initialize Tabulator for export
let tabulatorInstance = null;

document.addEventListener("DOMContentLoaded", function () {
  // Legacy single-series chart (no operator observation table)
  if (document.getElementById("caseDepthChart_1")) return;
  const depthsEl = document.getElementById("depth-data");
  const pcdEl = document.getElementById("pcd-data");
  if (depthsEl && pcdEl) {
    const depths = JSON.parse(depthsEl.textContent || "[]").map(Number);
    const pcdValues = JSON.parse(pcdEl.textContent || "[]").map(Number);
    const chartEl = document.getElementById("caseDepthChart");
    if (chartEl) {
      window.caseDepthChartInstance = new Chart(chartEl.getContext("2d"), {
        type: "line",
        data: {
          labels: depths,
          datasets: [
            {
              label: "Root Dia",
              data: pcdValues,
              borderColor: "blue",
              backgroundColor: "blue",
              fill: false,
              tension: 0.3,
              pointStyle: "circle",
              pointRadius: 5,
            },
            {
              label: `Cut Off (${parseFloat(document.getElementById("cutOffInput")?.value) || 500})`,
              data: Array(depths.length).fill(
                parseFloat(document.getElementById("cutOffInput")?.value) ||
                  500,
              ),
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
  }

  // // Tabulator initialization for export
  // const rowsEl = document.getElementById("depth-rows-data");
  // const container = document.getElementById("tabulator-export-container");
  // if (rowsEl && container) {
  //   let depthRows = JSON.parse(rowsEl.textContent || "[]");
  //   // Ensure all rows have numeric values where applicable
  //   depthRows = depthRows.map((row) => ({
  //     depth: row.depth ? parseFloat(row.depth) : "",
  //     pcd: row.pcd ? parseFloat(row.pcd) : "",
  //     surface: row.surface ? row.surface.trim() : "",
  //     core: row.core ? row.core.trim() : "",
  //   }));

  //   tabulatorInstance = new Tabulator(container, {
  //     data: depthRows,
  //     columns: [
  //       {
  //         title: "Case Depth (mm)",
  //         field: "depth",
  //         hozAlign: "center",
  //         headerSort: false,
  //         sorter: false,
  //         width: 120,
  //       },
  //       {
  //         title: "PCD",
  //         field: "pcd",
  //         hozAlign: "center",
  //         headerSort: false,
  //         sorter: false,
  //         width: 100,
  //       },
  //       {
  //         title: "Surface Hardness (HRA)",
  //         field: "surface",
  //         hozAlign: "center",
  //         headerSort: false,
  //         sorter: false,
  //         width: 140,
  //       },
  //       {
  //         title: "Core Hardness (HV)",
  //         field: "core",
  //         hozAlign: "center",
  //         headerSort: false,
  //         sorter: false,
  //         width: 140,
  //       },
  //     ],
  //     layout: "fitColumns",
  //     columnDefaults: {
  //       headerFilter: false,
  //       valign: "middle",
  //     },
  //   });
  // }
});

const pdfBtn = document.getElementById("pdfBtn");
if (pdfBtn) {
  pdfBtn.addEventListener("click", async function () {
    const { jsPDF } = window.jspdf || {};
    if (!jsPDF || typeof html2canvas === "undefined") {
      Swal.fire("Error", "PDF libraries not loaded.", "error");
      return;
    }

    // Hide action controls from PDF output.
    const hideSelectors = [
      ".pdf-hide",
      ".add-col",
      ".remove-col",
      "#addDepthRowContainer",
      "#verifyBtn",
      "#approveBtn",
      "#submitReport",
    ];
    const hiddenElements = [];
    hideSelectors.forEach((selector) => {
      document.querySelectorAll(selector).forEach((el) => {
        hiddenElements.push({
          el,
          display: el.style.display,
          visibility: el.style.visibility,
        });
        el.style.display = "none";
        el.style.visibility = "hidden";
      });
    });

    document
      .querySelectorAll(".is-invalid")
      .forEach((el) => el.classList.remove("is-invalid"));

    const restoreHidden = () => {
      hiddenElements.forEach(({ el, display, visibility }) => {
        el.style.display = display;
        el.style.visibility = visibility;
      });
      if (typeof checkSpecCompliance === "function") checkSpecCompliance();
    };

    try {
      const pdf = new jsPDF("p", "mm", "a4");
      const pageWidth = pdf.internal.pageSize.getWidth();
      const pageHeight = pdf.internal.pageSize.getHeight();
      const margin = 6;
      const targetIds = ["mainPage", "microPage"];

      for (let i = 0; i < targetIds.length; i += 1) {
        const section = document.getElementById(targetIds[i]);
        if (!section) continue;

        const canvas = await html2canvas(section, {
          scale: 2,
          useCORS: true,
          backgroundColor: "#ffffff",
        });
        const imgData = canvas.toDataURL("image/png");
        const imgWidth = pageWidth - margin * 2;
        const imgHeight = (canvas.height * imgWidth) / canvas.width;

        if (i > 0) pdf.addPage();

        let y = margin;
        let remainingHeight = imgHeight;
        let renderedHeight = 0;

        // Slice long page content over multiple A4 pages.
        while (remainingHeight > 0) {
          const renderHeight = Math.min(
            remainingHeight,
            pageHeight - margin * 2,
          );
          const sourceY = (renderedHeight * canvas.height) / imgHeight;
          const sourceHeight = (renderHeight * canvas.height) / imgHeight;

          const pageCanvas = document.createElement("canvas");
          pageCanvas.width = canvas.width;
          pageCanvas.height = sourceHeight;
          const pageCtx = pageCanvas.getContext("2d");
          pageCtx.drawImage(
            canvas,
            0,
            sourceY,
            canvas.width,
            sourceHeight,
            0,
            0,
            canvas.width,
            sourceHeight,
          );

          const pageImg = pageCanvas.toDataURL("image/png");
          pdf.addImage(pageImg, "PNG", margin, y, imgWidth, renderHeight);

          renderedHeight += renderHeight;
          remainingHeight -= renderHeight;
          if (remainingHeight > 0) {
            pdf.addPage();
            y = margin;
          }
        }
      }

      pdf.save(`Metallurgy_Report_${reportNo}.pdf`);
    } catch (err) {
      Swal.fire("Error", "Unable to generate PDF.", "error");
    } finally {
      restoreHidden();
    }
  });
}

const printBtn = document.getElementById("printBtn");
if (printBtn) {
  printBtn.addEventListener("click", function () {
    const chartCanvas =
      document.getElementById("caseDepthChart_1") ||
      document.getElementById("caseDepthChart");
    if (chartCanvas) {
      const chartImage = chartCanvas.toDataURL("image/png");
      chartCanvas.outerHTML = `<img src="${chartImage}" class="chart-image-style" alt="Case Depth Chart">`;
    }
    const printWindow = window.open("", "_blank");
    if (!printWindow) return;
    printWindow.document.write(`
      <html>
        <head>
          <title>Print</title>
          <link rel="stylesheet" href="/static/internal/css/metallurgy/view_report.css">
          <style>@page { size: A4; margin: 5mm 8mm; } body { margin: 0; padding: 0; }</style>
        </head>
        <body>
          <div class="pdf-page">${document.getElementById("mainPage")?.outerHTML || ""}</div>
          <div class="pdf-page">${document.getElementById("microPage")?.outerHTML || ""}</div>
        </body>
      </html>
    `);
    printWindow.document.close();
    printWindow.print();
  });
}

const excelBtn = document.getElementById("excelBtn");
if (excelBtn) {
  excelBtn.addEventListener("click", function () {
    // Cleanup: remove validation styling and hide pdf-hide elements
    document
      .querySelectorAll(".is-invalid")
      .forEach((el) => el.classList.remove("is-invalid"));
    document
      .querySelectorAll(".pdf-hide")
      .forEach((el) => (el.style.display = "none"));

    if (!tabulatorInstance) {
      alert("Export data not ready. Please try again.");
      document
        .querySelectorAll(".pdf-hide")
        .forEach((el) => (el.style.display = ""));
      if (typeof checkSpecCompliance === "function") checkSpecCompliance();
      return;
    }

    tabulatorInstance.download("xlsx", `Metallurgy_Report_${reportNo}.xlsx`, {
      sheetName: "Observation Data",
    });

    // Restore
    document
      .querySelectorAll(".pdf-hide")
      .forEach((el) => (el.style.display = ""));
    if (typeof checkSpecCompliance === "function") checkSpecCompliance();
  });
}

window.addEventListener("DOMContentLoaded", function () {
  document.querySelectorAll("td[data-min][data-max]").forEach((td) => {
    const min = parseFloat(td.getAttribute("data-min"));
    const max = parseFloat(td.getAttribute("data-max"));
    const rawText = td.textContent.trim();
    const rangeMatch = rawText.match(/(\d+\.?\d*)\s*-\s*(\d+\.?\d*)/);
    let val = null;
    let minVal = null;
    let maxVal = null;
    if (rangeMatch) {
      minVal = parseFloat(rangeMatch[1]);
      maxVal = parseFloat(rangeMatch[2]);
    } else {
      const cleanedText = rawText.replace(/[^\d.-]/g, "");
      val = parseFloat(cleanedText);
    }
    if (
      (val !== null && (val < min || val > max)) ||
      (minVal !== null && (minVal < min || maxVal > max))
    ) {
      td.style.backgroundColor = "#ffe6e6";
      td.style.border = "2px solid red";
      td.title = `Value ${rawText} out of spec range (${min} - ${max})`;
    }
  });
  document.querySelectorAll("td[data-spec]").forEach((td) => {
    const expected = td.getAttribute("data-spec")?.trim().toLowerCase();
    const actual = td.textContent.trim().toLowerCase();
    if (expected && actual !== expected) {
      td.style.backgroundColor = "#ffe6e6";
      td.style.border = "2px solid red";
      td.title = `Expected "${expected}", but got "${actual}"`;
    }
  });
});

function applyDispositionHighlight(value) {
  const cell = document.getElementById("dispositionCell");
  if (!cell) return;
  cell.style.backgroundColor = "";
  cell.style.color = "";
  cell.style.fontWeight = "bold";
  cell.style.textAlign = "center";
  cell.style.border = "none";
  switch (value.trim().toUpperCase()) {
    case "ACCEPTED":
      cell.style.backgroundColor = "#198754";
      cell.style.color = "white";
      break;
    case "REJECTED":
      cell.style.backgroundColor = "#0d6efd";
      cell.style.color = "white";
      break;
    case "HOLD":
      cell.style.backgroundColor = "#ffc107";
      cell.style.color = "black";
      break;
  }
}

function updateSummaryFromObservations() {
  if (document.querySelector(".observation-table")) return;
  const surfaceInputs = Array.from(document.querySelectorAll("input")).filter(
    (input) => /^surface_\d+$/.test(input.name) || /^s\d+$/.test(input.name),
  );
  const coreInputs = Array.from(document.querySelectorAll("input")).filter(
    (input) => /^core_\d+$/.test(input.name) || /^r\d+$/.test(input.name),
  );
  const getCleanValues = (inputs) =>
    inputs
      .map((input) => parseFloat(input.value.trim().replace(/[^\d.-]/g, "")))
      .filter((val) => !isNaN(val));
  const surfaceValues = getCleanValues(surfaceInputs);
  const coreValues = getCleanValues(coreInputs);
  const surfaceSummary = document.querySelector('input[name="obs_surface"]');
  const coreSummary = document.querySelector('input[name="obs_core"]');
  if (surfaceSummary && surfaceValues.length) {
    surfaceSummary.value = `${Math.min(...surfaceValues)} - ${Math.max(...surfaceValues)}`;
  }
  if (coreSummary && coreValues.length) {
    coreSummary.value = `${Math.min(...coreValues)} - ${Math.max(...coreValues)}`;
  }
  if (typeof checkSpecCompliance === "function") {
    checkSpecCompliance();
  }
}

window.addEventListener("DOMContentLoaded", function () {
  setTimeout(() => {
    updateSummaryFromObservations();

    document.addEventListener("input", function (e) {
      if (e.target && /^surface_\d+$/.test(e.target.id)) {
        updateSummaryFromObservations();
      }
      if (e.target && /^core_\d+$/.test(e.target.id)) {
        updateSummaryFromObservations();
      }
      if (e.target && e.target.id === "input_case_micro") {
        const summary = document.getElementById("summary_case_micro");
        if (summary) summary.value = e.target.value;
      }
      if (e.target && e.target.id === "input_core_micro") {
        const summary = document.getElementById("summary_core_micro");
        if (summary) summary.value = e.target.value;
      }
      if (e.target && e.target.id === "input_gbo") {
        const summary = document.getElementById("summary_gbo");
        if (summary) summary.value = e.target.value;
      }
    });
  }, 100);
});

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

document.addEventListener("DOMContentLoaded", function () {
  const form = document.querySelector("#reportForm");
  if (form && !document.getElementById("observation_table_json")) {
    form.addEventListener("keydown", function (e) {
      if (e.key === "Enter") e.preventDefault();
    });
  }
});

// Ensure Chart.js paints after layout (metallurgy operator table + flex chart row).
function refreshMetallurgyCaseDepthChart() {
  const canvas = document.getElementById("caseDepthChart_1");
  if (!canvas || typeof Chart === "undefined") return;
  if (typeof generateGraph === "function") {
    generateGraph();
  }
  if (typeof updateEffectiveCaseDepth === "function") {
    updateEffectiveCaseDepth();
  }
}

document.addEventListener("DOMContentLoaded", function () {
  if (!document.querySelector(".metallurgy-report-view")) return;
  requestAnimationFrame(refreshMetallurgyCaseDepthChart);
  setTimeout(refreshMetallurgyCaseDepthChart, 80);
  setTimeout(refreshMetallurgyCaseDepthChart, 250);
});

window.addEventListener("load", function () {
  if (!document.querySelector(".metallurgy-report-view")) return;
  setTimeout(refreshMetallurgyCaseDepthChart, 50);
});
