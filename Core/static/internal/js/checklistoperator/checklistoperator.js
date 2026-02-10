let checklistIndex = 0;
let checklistItems = [];
let checklistData = [];

document.addEventListener("DOMContentLoaded", function () {
  const proceedBtn = document.getElementById("proceedBtn");
  const submitBtn = document.getElementById("submitBtn");

  // ----------------- PROCEED BUTTON -----------------
  proceedBtn.addEventListener("click", function () {
    const operatorQR = document.getElementById("operatorQR").value.trim();
    const machineQR = document.getElementById("machineQR").value.trim();

    if (!operatorQR || !machineQR) {
      Swal.fire("Missing Info", "Please fill in both QR codes.", "warning");
      return;
    }

    Swal.fire({
      title: "Fetching Checklist...",
      text: "Please wait while we load the machine details.",
      allowOutsideClick: false,
      allowEscapeKey: false,
      didOpen: () => Swal.showLoading(),
    });

    fetch(`/get_machine_details/?qr=${machineQR}`)
      .then((response) => response.json())
      .then((data) => {
        Swal.close();

        if (data.success) {
          document.getElementById("qrSection").style.display = "none";
          document.getElementById("checklistForm").style.display = "block";
          document.getElementById("machineHeader").innerText =
            `Checklist for: ${data.machine_id} (${data.machine_type})`;
          document.getElementById("hiddenOperatorQR").value = operatorQR;
          document.getElementById("hiddenMachineQR").value = machineQR;

          checklistData = new Array(data.checklist_labels.length)
            .fill()
            .map(() => ({
              value: "",
              image: null,
            }));
          checklistItems = data.checklist_labels;
          checklistIndex = 0;

          const checklistStepper = document.getElementById("checklistStepper");
          checklistStepper.innerHTML = "";

          data.checklist_labels.forEach((item, index) => {
            const label = item.label;
            const imageUrl = item.image_url;
            const isFirst = index === 0;
            const isLast = index === data.checklist_labels.length - 1;

            const stepDiv = document.createElement("div");
            stepDiv.className = "checklist-step";
            stepDiv.id = `checklist_${index}`;
            stepDiv.style.display = index === 0 ? "block" : "none";

            stepDiv.innerHTML = `
              <div class="p-4">
                <div class="mb-3 border p-3 rounded bg-light">
                  <label class="fw-bold">Checklist Label</label>
                  <input type="text" name="label_${index}" class="form-control" value="${label}" readonly />

                  ${
                    imageUrl
                      ? `<div class="mt-2"><img src="${imageUrl}" alt="Reference" style="max-height: 150px; border-radius: 5px; border: 1px solid #ccc;" /></div>`
                      : ""
                  }

                  <label class="mt-2">Value</label>
                  <input type="text" name="value_${index}" class="form-control" autocomplete="off" required />

                  <label class="mt-2 fw-bold">Image</label>
                  <div class="d-flex align-items-center mt-2">
                    <button type="button" class="btn btn-outline-primary btn-sm me-2" onclick="openCamera(${index})">📷 Take Photo</button>
                    <input type="file" name="image_${index}" class="form-control image-input" accept="image/*" capture="environment" style="display: none;" />
                  </div>
                  <div id="preview_${index}" class="mt-2 image-preview"></div>

                  <div class="mt-4 d-flex justify-content-between">
                    ${
                      !isFirst
                        ? `<button type="button" class="btn btn-secondary prevBtn">Previous</button>`
                        : `<div></div>`
                    }
                    ${
                      !isLast
                        ? `<button type="button" class="btn btn-primary nextBtn" disabled>Next</button>`
                        : `<div></div>`
                    }
                  </div>
                </div>
              </div>
            `;
            checklistStepper.appendChild(stepDiv);
          });

          attachEventListeners();
          renderChecklistItem();

          Swal.fire({
            icon: "success",
            title: "Checklist Loaded!",
            text: `Loaded ${checklistItems.length} items for ${data.machine_name}.`,
            timer: 1500,
            showConfirmButton: false,
          });
        } else {
          Swal.fire("Error", "Machine not found.", "error");
        }
      })
      .catch((err) => {
        console.error(err);
        Swal.close();
        Swal.fire("Error", "Unable to fetch checklist data.", "error");
      });
  });

  // ----------------- SUBMIT BUTTON -----------------
  submitBtn.addEventListener("click", function (e) {
    e.preventDefault();

    Swal.fire({
      title: "Confirm Submission?",
      text: "Do you want to save this checklist?",
      icon: "question",
      showCancelButton: true,
      confirmButtonText: "Yes, Submit",
      cancelButtonText: "Cancel",
      confirmButtonColor: "#3085d6",
      cancelButtonColor: "#d33",
    }).then((result) => {
      if (result.isConfirmed) {
        Swal.fire({
          title: "Submitting...",
          text: "Please wait while we save your checklist.",
          allowOutsideClick: false,
          allowEscapeKey: false,
          didOpen: () => Swal.showLoading(),
        });

        setTimeout(() => {
          Swal.close();
          Swal.fire({
            icon: "success",
            title: "Submitted Successfully!",
            text: "Checklist has been saved successfully.",
            confirmButtonColor: "#3085d6",
          }).then(() => {
            document.getElementById("checklistForm").submit();
          });
        }, 1000);
      }
    });
  });

  // ----------------- EVENT LISTENERS -----------------
  function attachEventListeners() {
    document
      .querySelectorAll("input[type='text'][name^='value_']")
      .forEach((input, index) => {
        input.addEventListener("input", () => {
          const nextBtn = input
            .closest(".checklist-step")
            .querySelector(".nextBtn");
          if (nextBtn) nextBtn.disabled = !input.value.trim();
        });
      });

    document.querySelectorAll(".nextBtn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const input = btn
          .closest(".checklist-step")
          .querySelector(`input[name='value_${checklistIndex}']`);
        if (!input.value.trim()) {
          Swal.fire(
            "Missing Input",
            "Please enter a value before continuing.",
            "warning",
          );
          return;
        }
        checklistData[checklistIndex].value = input.value;
        if (checklistIndex < checklistItems.length - 1) {
          checklistIndex++;
          renderChecklistItem();
        }
      });
    });

    document.querySelectorAll(".prevBtn").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (checklistIndex > 0) {
          checklistIndex--;
          renderChecklistItem();
        }
      });
    });
  }

  function renderChecklistItem() {
    checklistItems.forEach((_, index) => {
      const step = document.getElementById(`checklist_${index}`);
      step.style.display = index === checklistIndex ? "block" : "none";
    });

    submitBtn.style.display =
      checklistIndex === checklistItems.length - 1 ? "inline-block" : "none";
  }

  // ----------------- IMAGE PREVIEW -----------------
  function previewImage(file, previewId) {
    const reader = new FileReader();
    reader.onload = function (e) {
      document.getElementById(previewId).innerHTML = `
        <p class="mb-2">
            <strong style="font-weight: 700; font-size: 15px;">
                Selected File:
            </strong>
            <span style="font-weight: 600;">${file.name}</span>
        </p>

        <img
            src="${e.target.result}"
            alt="Preview"
            style="
                width: 650px;
                max-width: 100%;
                border: 1px solid #ccc;
                border-radius: 8px;
                margin-top: 8px;
            "
        />
    `;
      checklistData[checklistIndex].image = e.target.result;
    };
    reader.readAsDataURL(file);
  }

  // ----------------- OPEN CAMERA -----------------
  window.openCamera = function (index) {
    const fileInput = document.querySelector(`input[name='image_${index}']`);
    fileInput.value = ""; // reset previous
    fileInput.click();

    fileInput.onchange = function (event) {
      const file = event.target.files[0];
      if (file) previewImage(file, `preview_${index}`);
    };
  };
});

let html5Qr;
let isScanning = false;
let currentScanTarget = null;
const scanButtons = {};

// Attach scan button listeners when DOM is ready (safer)
document.addEventListener("DOMContentLoaded", function () {
  const scanOperatorBtn = document.getElementById("scanOperatorBtn");
  const scanMachineBtn = document.getElementById("scanMachineBtn");

  if (scanOperatorBtn) {
    scanButtons.operator = scanOperatorBtn;
    scanOperatorBtn.addEventListener("click", () => startScanner("operatorQR"));
  } else {
    console.warn("scanOperatorBtn not found");
  }

  if (scanMachineBtn) {
    scanButtons.machine = scanMachineBtn;
    scanMachineBtn.addEventListener("click", () => startScanner("machineQR"));
  } else {
    console.warn("scanMachineBtn not found");
  }
});

function updateScanButtons() {
  // Update button label to indicate scanning state
  if (scanButtons.operator) {
    scanButtons.operator.innerText =
      isScanning && currentScanTarget === "operatorQR" ? "Stop" : "Scan";
  }
  if (scanButtons.machine) {
    scanButtons.machine.innerText =
      isScanning && currentScanTarget === "machineQR" ? "Stop" : "Scan";
  }
}

function stopScanner() {
  return new Promise((resolve) => {
    const scannerBox = document.getElementById("qr-reader");
    if (!html5Qr || !isScanning) {
      if (scannerBox) scannerBox.style.display = "none";
      isScanning = false;
      currentScanTarget = null;
      updateScanButtons();
      resolve();
      return;
    }

    // Defensive: html5Qr.stop() may throw synchronously if internal state isn't running
    try {
      const stopPromise = html5Qr.stop();
      if (stopPromise && typeof stopPromise.then === "function") {
        stopPromise
          .then(() => {
            try {
              html5Qr.clear();
            } catch (e) {
              /* ignore */
            }
            if (scannerBox) scannerBox.style.display = "none";
            const statusEl = document.getElementById("qr-status");
            if (statusEl && statusEl.parentNode)
              statusEl.parentNode.removeChild(statusEl);
            isScanning = false;
            currentScanTarget = null;
            updateScanButtons();
            resolve();
          })
          .catch((err) => {
            console.warn("stop failed", err);
            try {
              html5Qr.clear();
            } catch (e) {
              /* ignore */
            }
            if (scannerBox) scannerBox.style.display = "none";
            const statusEl = document.getElementById("qr-status");
            if (statusEl && statusEl.parentNode)
              statusEl.parentNode.removeChild(statusEl);
            isScanning = false;
            currentScanTarget = null;
            updateScanButtons();
            resolve();
          });
      } else {
        // Fallback if stop didn't return a promise
        try {
          html5Qr.clear();
        } catch (e) {
          /* ignore */
        }
        if (scannerBox) scannerBox.style.display = "none";
        const statusEl = document.getElementById("qr-status");
        if (statusEl && statusEl.parentNode)
          statusEl.parentNode.removeChild(statusEl);
        isScanning = false;
        currentScanTarget = null;
        updateScanButtons();
        resolve();
      }
    } catch (err) {
      console.warn("stop() threw synchronously", err);
      try {
        html5Qr.clear();
      } catch (e) {
        /* ignore */
      }
      if (scannerBox) scannerBox.style.display = "none";
      const statusEl = document.getElementById("qr-status");
      if (statusEl && statusEl.parentNode)
        statusEl.parentNode.removeChild(statusEl);
      isScanning = false;
      currentScanTarget = null;
      updateScanButtons();
      resolve();
    }
  });
}

function startScanner(targetInputId) {
  const scannerBox = document.getElementById("qr-reader");
  if (!scannerBox) {
    console.error("QR reader container not found");
    Swal.fire("Error", "QR reader container not found on the page.", "error");
    return;
  }

  // Toggle behavior: if already scanning the same target, stop; if scanning different target, restart
  if (isScanning && currentScanTarget === targetInputId) {
    stopScanner();
    return;
  }

  // If scanning another target, stop it first then start new
  if (isScanning && currentScanTarget !== targetInputId) {
    stopScanner().then(() => {
      // small delay to ensure cleanup
      setTimeout(() => launchScanner(targetInputId), 150);
    });
    return;
  }

  // show container and clear previous contents before starting scanner
  scannerBox.style.display = "block";
  scannerBox.innerHTML = "";

  launchScanner(targetInputId);
}

function launchScanner(targetInputId) {
  // Defensive check: ensure the library loaded
  if (typeof Html5Qrcode === "undefined") {
    console.error(
      "Html5Qrcode is not defined. The html5-qrcode script may not have loaded.",
    );
    console.log(
      "Check the Network tab to confirm https://unpkg.com/html5-qrcode/minified/html5-qrcode.min.js loaded without errors and there are no CSP/mixed-content blocks.",
    );
    Swal.fire(
      "Scanner Error",
      "Scanner library not loaded. Check browser console / network and ensure the html5-qrcode script is reachable.",
      "error",
    );
    return;
  }

  const scannerBox = document.getElementById("qr-reader");
  html5Qr = new Html5Qrcode("qr-reader");
  isScanning = true;
  currentScanTarget = targetInputId;
  updateScanButtons();

  // status element inside scanner
  let statusEl = document.getElementById("qr-status");
  if (!statusEl) {
    statusEl = document.createElement("div");
    statusEl.id = "qr-status";
    statusEl.style.cssText =
      "position:absolute; bottom:10px; left:50%; transform:translateX(-50%); background:rgba(0,0,0,0.6); color:#fff; padding:6px 10px; border-radius:6px; z-index:10000;";
    if (scannerBox) scannerBox.appendChild(statusEl);
  }
  statusEl.textContent = "Scanning...";

  html5Qr
    .start(
      { facingMode: "environment" },
      { fps: 10, qrbox: 250 },
      (decodedText) => {
        // Keep scanner running and populate the same targetInput each scan
        const input = document.getElementById(targetInputId);
        if (input) input.value = decodedText;

        // brief visual feedback
        statusEl.textContent = `Last scan: ${decodedText}`;
        const prevBg = statusEl.style.background;
        statusEl.style.background = "#2d7a2d";
        setTimeout(() => {
          if (statusEl) statusEl.style.background = prevBg;
        }, 300);
      },
    )
    .catch((err) => {
      console.error("Camera error", err);
      Swal.fire(
        "Camera Error",
        "Unable to access camera: " + (err.message || err),
        "error",
      );
      // ensure state is cleaned up on failure
      isScanning = false;
      currentScanTarget = null;
      updateScanButtons();
      if (scannerBox) scannerBox.style.display = "none";
    });
}
