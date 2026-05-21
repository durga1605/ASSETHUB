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

function isRenderableImageSrc(src) {
  if (!src) return false;
  const value = String(src).trim();
  return (
    value.length > 0 &&
    value !== "#" &&
    !value.endsWith("#") &&
    !value.startsWith("blob:null")
  );
}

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
        const verifiedEl = document.getElementById("verifiedBy");
        if (verifiedEl) {
          verifiedEl.innerHTML = `<span>Verified by ${data.verified_by}</span>`;
        }
        Swal.fire({
          icon: "success",
          title: "Verified",
          text: "Report verified successfully.",
          timer: 1800,
          showConfirmButton: false,
        }).then(() => window.location.reload());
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
        const approvedEl = document.getElementById("approvedBy");
        if (approvedEl) {
          approvedEl.innerHTML = `<span>Approved by ${data.approved_by}</span>`;
        }
        Swal.fire({
          icon: "success",
          title: "Approved",
          text: "Report approved successfully.",
          timer: 1800,
          showConfirmButton: false,
        }).then(() => window.location.reload());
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
      preview.classList.remove("micro-photo-hidden");
    };
    reader.readAsDataURL(file);
  } else if (preview) {
    preview.src = "";
    preview.style.display = "none";
    preview.classList.add("micro-photo-hidden");
  }
}

const MICRO_PREVIEW_IDS = {
  micro_case: "preview_case",
  micro_core: "preview_core",
  micro_scale: "preview_other",
  micro_nmtp: "preview_nmtp",
};

document.addEventListener("DOMContentLoaded", function () {
  Object.entries(MICRO_PREVIEW_IDS).forEach(([inputId, previewId]) => {
    const input = document.getElementById(inputId);
    if (input) {
      input.addEventListener("change", function () {
        previewImage(this, previewId);
      });
    }
  });

  document
    .querySelectorAll(".micro-photo-img, .part-drawing-img")
    .forEach((img) => {
      const src = img.getAttribute("src") || "";
      if (isRenderableImageSrc(src)) {
        img.style.display = "block";
        img.classList.remove("micro-photo-hidden");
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
      backgroundColor: "#ffffff",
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
          backgroundColor: "#ffffff",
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

/**
 * PDF export tuned for zoom clarity (~300 DPI equivalent on A4).
 * Size controlled by max pixel width, not heavy JPEG crushing.
 */
const PDF_CAPTURE_SCALE = 2;
const PDF_PAGE_JPEG_QUALITY = 0.98;
const PDF_PHOTO_JPEG_QUALITY = 0.96;
const PDF_PAGE_MAX_WIDTH_PX = 2480;
const PDF_MICRO_MAX_WIDTH = 800;
const PDF_DRAWING_MAX_WIDTH = 1200;
const PDF_CHART_MAX_WIDTH = 1100;

function exportCanvasWithWhiteBackground(
  sourceCanvas,
  maxWidth,
  mimeType = "image/png",
  quality,
) {
  if (!sourceCanvas?.width || !sourceCanvas?.height) {
    return null;
  }
  let width = sourceCanvas.width;
  let height = sourceCanvas.height;
  if (width > maxWidth) {
    height = Math.round((height * maxWidth) / width);
    width = maxWidth;
  }
  const exportCanvas = document.createElement("canvas");
  exportCanvas.width = width;
  exportCanvas.height = height;
  const ctx = exportCanvas.getContext("2d");
  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, width, height);
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = "high";
  ctx.drawImage(sourceCanvas, 0, 0, width, height);
  if (mimeType === "image/png") {
    return exportCanvas.toDataURL("image/png");
  }
  return exportCanvas.toDataURL("image/jpeg", quality ?? PDF_PAGE_JPEG_QUALITY);
}

async function fetchImageAsJpegDataUrl(url, maxWidth, quality) {
  const response = await fetch(url, { credentials: "same-origin" });
  if (!response.ok) {
    throw new Error(`Image fetch failed: ${response.status}`);
  }
  const blob = await response.blob();
  const objectUrl = URL.createObjectURL(blob);
  try {
    return await new Promise((resolve, reject) => {
      const image = new Image();
      image.onload = () => {
        let width = image.naturalWidth || image.width;
        let height = image.naturalHeight || image.height;
        if (!width || !height) {
          reject(new Error("Invalid image dimensions"));
          return;
        }
        if (width > maxWidth) {
          height = Math.round((height * maxWidth) / width);
          width = maxWidth;
        }
        const canvas = document.createElement("canvas");
        canvas.width = width;
        canvas.height = height;
        const ctx = canvas.getContext("2d");
        ctx.fillStyle = "#ffffff";
        ctx.fillRect(0, 0, width, height);
        ctx.imageSmoothingEnabled = true;
        ctx.imageSmoothingQuality = "high";
        ctx.drawImage(image, 0, 0, width, height);
        URL.revokeObjectURL(objectUrl);
        resolve(canvas.toDataURL("image/jpeg", quality));
      };
      image.onerror = () => {
        URL.revokeObjectURL(objectUrl);
        reject(new Error("Image decode failed"));
      };
      image.src = objectUrl;
    });
  } catch (err) {
    URL.revokeObjectURL(objectUrl);
    throw err;
  }
}

async function inlineImagesForPdf(root) {
  const restored = [];
  const images = root.querySelectorAll("img");
  for (const img of images) {
    const src = img.getAttribute("src");
    if (!isRenderableImageSrc(src) || src.startsWith("data:")) {
      if (isRenderableImageSrc(src)) {
        img.style.display = "block";
        img.classList.remove("micro-photo-hidden");
      }
      continue;
    }
    try {
      const maxWidth = img.classList.contains("part-drawing-img")
        ? PDF_DRAWING_MAX_WIDTH
        : PDF_MICRO_MAX_WIDTH;
      const dataUrl = await fetchImageAsJpegDataUrl(
        src,
        maxWidth,
        PDF_PHOTO_JPEG_QUALITY,
      );
      restored.push({
        img,
        src,
        display: img.style.display,
        visibility: img.style.visibility,
      });
      img.setAttribute("data-pdf-original-src", src);
      img.src = dataUrl;
      img.style.display = "block";
      img.style.visibility = "visible";
      img.classList.remove("micro-photo-hidden");
    } catch (err) {
      console.warn("PDF image inline skipped:", src, err);
    }
  }
  return restored;
}

function restoreInlinedImages(restored) {
  restored.forEach(({ img, src, display, visibility }) => {
    img.src = src;
    img.style.display = display;
    img.style.visibility = visibility;
    img.removeAttribute("data-pdf-original-src");
  });
}

function hideElementsForPdf(selectors) {
  const hiddenElements = [];
  selectors.forEach((selector) => {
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
  return hiddenElements;
}

function restoreHiddenElements(hiddenElements) {
  hiddenElements.forEach(({ el, display, visibility }) => {
    el.style.display = display;
    el.style.visibility = visibility;
  });
}

function replaceChartsWithCompressedImages(root) {
  const restored = [];
  root.querySelectorAll("canvas").forEach((canvas) => {
    if (!canvas.width || !canvas.height) return;
    try {
      const dataUrl = exportCanvasWithWhiteBackground(
        canvas,
        PDF_CHART_MAX_WIDTH,
        "image/png",
      );
      if (!dataUrl) return;

      const img = document.createElement("img");
      img.src = dataUrl;
      img.className = "pdf-chart-snapshot";
      img.style.width = "100%";
      img.style.height = "auto";
      img.style.maxHeight = "320px";
      img.style.imageRendering = "auto";
      img.style.display = "block";
      img.style.background = "#ffffff";
      restored.push({
        canvas,
        parent: canvas.parentNode,
        nextSibling: canvas.nextSibling,
      });
      canvas.parentNode.replaceChild(img, canvas);
    } catch (err) {
      console.warn("Chart export skipped:", err);
    }
  });
  return restored;
}

function restoreChartCanvases(restored) {
  restored.forEach(({ canvas, parent, nextSibling }) => {
    const snapshot = parent.querySelector(".pdf-chart-snapshot");
    if (!snapshot) return;
    if (nextSibling) {
      parent.insertBefore(canvas, nextSibling);
    } else {
      parent.appendChild(canvas);
    }
    snapshot.remove();
  });
}

function downscaleCanvas(sourceCanvas, maxWidth) {
  let width = sourceCanvas.width;
  let height = sourceCanvas.height;
  if (width <= maxWidth) {
    return sourceCanvas;
  }
  height = Math.round((height * maxWidth) / width);
  width = maxWidth;
  const scaled = document.createElement("canvas");
  scaled.width = width;
  scaled.height = height;
  const ctx = scaled.getContext("2d");
  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, width, height);
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = "high";
  ctx.drawImage(sourceCanvas, 0, 0, width, height);
  return scaled;
}

async function captureSectionAsJpegSlices(
  section,
  pageWidth,
  pageHeight,
  margin,
) {
  const rawCanvas = await html2canvas(section, {
    scale: PDF_CAPTURE_SCALE,
    useCORS: true,
    allowTaint: false,
    backgroundColor: "#ffffff",
    logging: false,
    imageTimeout: 30000,
    letterRendering: true,
    removeContainer: true,
  });
  const canvas = downscaleCanvas(rawCanvas, PDF_PAGE_MAX_WIDTH_PX);

  const imgWidth = pageWidth - margin * 2;
  const imgHeight = (canvas.height * imgWidth) / canvas.width;
  const slices = [];
  let renderedHeight = 0;
  let remainingHeight = imgHeight;

  while (remainingHeight > 0) {
    const renderHeight = Math.min(remainingHeight, pageHeight - margin * 2);
    const sourceY = (renderedHeight * canvas.height) / imgHeight;
    const sourceHeight = (renderHeight * canvas.height) / imgHeight;

    const pageCanvas = document.createElement("canvas");
    pageCanvas.width = canvas.width;
    pageCanvas.height = Math.max(1, Math.round(sourceHeight));
    const pageCtx = pageCanvas.getContext("2d");
    pageCtx.fillStyle = "#ffffff";
    pageCtx.fillRect(0, 0, pageCanvas.width, pageCanvas.height);
    pageCtx.drawImage(
      canvas,
      0,
      sourceY,
      canvas.width,
      sourceHeight,
      0,
      0,
      canvas.width,
      pageCanvas.height,
    );

    slices.push({
      dataUrl: pageCanvas.toDataURL("image/jpeg", PDF_PAGE_JPEG_QUALITY),
      renderHeight,
    });

    renderedHeight += renderHeight;
    remainingHeight -= renderHeight;
  }

  return slices;
}

const pdfBtn = document.getElementById("pdfBtn");
if (pdfBtn) {
  pdfBtn.addEventListener("click", async function () {
    const { jsPDF } = window.jspdf || {};
    if (!jsPDF || typeof html2canvas === "undefined") {
      Swal.fire("Error", "PDF libraries not loaded.", "error");
      return;
    }

    const hideSelectors = [
      ".pdf-hide",
      ".add-col",
      ".remove-col",
      "#addDepthRowContainer",
      "#verifyBtn",
      "#approveBtn",
      "#submitReport",
      ".micro-input-file",
      "input[type='file']",
    ];
    const hiddenElements = hideElementsForPdf(hideSelectors);

    document
      .querySelectorAll(".is-invalid")
      .forEach((el) => el.classList.remove("is-invalid"));

    document.querySelectorAll(".micro-photo-hidden").forEach((img) => {
      if (isRenderableImageSrc(img.getAttribute("src"))) {
        img.classList.remove("micro-photo-hidden");
        img.style.display = "block";
      }
    });

    let restoredImages = [];
    let restoredCharts = [];
    const restoreAll = () => {
      restoreChartCanvases(restoredCharts);
      restoreInlinedImages(restoredImages);
      restoreHiddenElements(hiddenElements);
      if (typeof checkSpecCompliance === "function") checkSpecCompliance();
      if (typeof refreshMetallurgyCaseDepthChart === "function") {
        refreshMetallurgyCaseDepthChart();
      }
    };

    try {
      Swal.fire({
        title: "Generating PDF...",
        allowOutsideClick: false,
        didOpen: () => Swal.showLoading(),
      });

      const pdf = new jsPDF("p", "mm", "a4");
      const pageWidth = pdf.internal.pageSize.getWidth();
      const pageHeight = pdf.internal.pageSize.getHeight();
      const margin = 6;
      const targetIds = ["mainPage", "microPage"];
      let firstPage = true;

      for (let i = 0; i < targetIds.length; i += 1) {
        const section = document.getElementById(targetIds[i]);
        if (!section) continue;

        restoredImages = restoredImages.concat(
          await inlineImagesForPdf(section),
        );
        section.classList.add("pdf-capture-prep");
        restoredCharts = restoredCharts.concat(
          replaceChartsWithCompressedImages(section),
        );
        await new Promise((resolve) => setTimeout(resolve, 200));

        const slices = await captureSectionAsJpegSlices(
          section,
          pageWidth,
          pageHeight,
          margin,
        );

        slices.forEach((slice) => {
          if (!firstPage) {
            pdf.addPage();
          } else {
            firstPage = false;
          }
          pdf.addImage(
            slice.dataUrl,
            "JPEG",
            margin,
            margin,
            pageWidth - margin * 2,
            slice.renderHeight,
          );
        });

        section.classList.remove("pdf-capture-prep");
      }

      Swal.close();
      pdf.save(`Metallurgy_Report_${reportNo}.pdf`);
    } catch (err) {
      console.error("PDF generation failed:", err);
      Swal.fire("Error", "Unable to generate PDF.", "error");
    } finally {
      restoreAll();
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
