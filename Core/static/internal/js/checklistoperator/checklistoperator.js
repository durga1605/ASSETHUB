let checklistIndex = 0;
let checklistItems = [];
let checklistData = [];

document.addEventListener("DOMContentLoaded", function () {
  const operatorInput = document.getElementById("operatorQR");
  const machineInput = document.getElementById("machineQR");
  const proceedBtn = document.getElementById("proceedBtn");
  const submitBtn = document.getElementById("submitBtn");
  const checklistForm = document.getElementById("checklistForm");
  const qrSection = document.getElementById("qrSection");
  const checklistStepper = document.getElementById("checklistStepper");

  operatorInput.focus();

  // Proceed button - fetch checklist
  proceedBtn.addEventListener("click", async function (e) {
    e.preventDefault();

    const operatorQR = operatorInput.value.trim();
    const machineQR = machineInput.value.trim();

    if (!operatorQR || !machineQR) {
      Swal.fire("Missing Info", "Please scan both Operator and Machine QR codes.", "warning");
      return;
    }

    Swal.fire({
      title: "Fetching Checklist...",
      text: "Please wait while we load the machine details.",
      allowOutsideClick: false,
      allowEscapeKey: false,
      didOpen: () => Swal.showLoading(),
    });

    try {
      const response = await fetch(`/get_machine_details/?qr=${machineQR}`);
      const data = await response.json();
      Swal.close();

      if (!data.success) {
        Swal.fire("Error", "Machine not found or invalid response.", "error");
        return;
      }

      // Hide QR section & show checklist form
      qrSection.style.display = "none";
      checklistForm.style.display = "block";

      document.getElementById("machineHeader").innerText =
        `Checklist for: ${data.machine_id} (${data.machine_type})`;
      document.getElementById("hiddenOperatorQR").value = operatorQR;
      document.getElementById("hiddenMachineQR").value = machineQR;

      checklistItems = data.checklist_labels;
      checklistData = checklistItems.map(() => ({ value: "", image: null }));
      checklistIndex = 0;

      checklistStepper.innerHTML = "";
      generateChecklistSteps();
      attachEventListeners();

      Swal.fire({
        icon: "success",
        title: "Checklist Loaded!",
        text: `Loaded ${checklistItems.length} items for ${data.machine_type}.`,
        timer: 1500,
        showConfirmButton: false,
      });

    } catch (err) {
      console.error(err);
      Swal.fire("Error", "Unable to fetch checklist data.", "error");
    }
  });

  // Generate checklist steps dynamically
  function generateChecklistSteps() {
    checklistItems.forEach((item, index) => {
      const isFirst = index === 0;
      const isLast = index === checklistItems.length - 1;

      const stepDiv = document.createElement("div");
      stepDiv.className = "checklist-step";
      stepDiv.id = `checklist_${index}`;
      stepDiv.style.display = index === 0 ? "block" : "none";

      stepDiv.innerHTML = `
        <div class="mb-3 border p-3 rounded bg-light shadow-sm">
          <label class="fw-bold">Checklist Label</label>
          <input type="text" name="label_${index}" class="form-control" value="${item.label}" readonly />

          ${item.image_url ? `
            <div class="mt-2 text-start">
              <img src="${item.image_url}" alt="Reference" style="max-height:150px;border-radius:5px;border:1px solid #ccc;" />
            </div>` : ""}

          <label class="mt-2 fw-bold">Value</label>
          <input type="text" name="value_${index}" class="form-control checklist-value" required />

          <label class="mt-2 fw-bold">Image</label>
          <div class="d-flex align-items-center">
            <button type="button" class="btn btn-outline-primary btn-sm me-2" id="captureBtn_${index}">📷 Take Photo</button>
            <input type="file" name="image_${index}" class="form-control" accept="image/*" capture="environment" data-preview="preview_${index}" style="display: none;" />
          </div>
          <small class="text-muted">Tap to capture photo from camera or select from gallery.</small>
          <div id="preview_${index}" class="mt-2 image-preview"></div>

          <div class="mt-4 d-flex justify-content-between">
            ${!isFirst ? `<button type="button" class="btn btn-secondary prevBtn">Previous</button>` : `<div></div>`}
            ${!isLast ? `<button type="button" class="btn btn-primary nextBtn" disabled>Next</button>` : `<div></div>`}
          </div>
        </div>
      `;
      checklistStepper.appendChild(stepDiv);
    });
  }

  // Attach all event listeners for stepper, buttons, and file inputs
  function attachEventListeners() {
    // Enable Next button when value entered
    document.querySelectorAll(".checklist-value").forEach((input) => {
      input.addEventListener("input", () => {
        const nextBtn = input.closest(".checklist-step").querySelector(".nextBtn");
        if (nextBtn) nextBtn.disabled = !input.value.trim();
      });
    });

    // Next button click
    document.querySelectorAll(".nextBtn").forEach((btn, idx) => {
      btn.addEventListener("click", () => {
        const currentStep = btn.closest(".checklist-step");
        const input = currentStep.querySelector(".checklist-value");
        if (!input.value.trim()) {
          Swal.fire("Required", "Please fill in a value before continuing.", "warning");
          return;
        }
        checklistData[checklistIndex].value = input.value;
        checklistIndex++;
        renderChecklistItem();
      });
    });

    // Previous button click
    document.querySelectorAll(".prevBtn").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (checklistIndex > 0) {
          checklistIndex--;
          renderChecklistItem();
        }
      });
    });

    // Camera button & file input logic
    document.querySelectorAll("[id^='captureBtn_']").forEach((btn, idx) => {
      btn.addEventListener("click", () => {
        const fileInput = btn.nextElementSibling;
        fileInput.click();
      });
    });

    // File preview logic
    document.querySelectorAll("input[type='file']").forEach((fileInput, idx) => {
      fileInput.addEventListener("change", (event) => {
        const previewId = event.target.dataset.preview;
        const file = event.target.files[0];
        if (!file) return;

        const reader = new FileReader();
        reader.onload = function (e) {
          document.getElementById(previewId).innerHTML = `
            <p class="mb-1"><strong>Selected File:</strong> ${file.name}</p>
            <img src="${e.target.result}" alt="Preview" style="max-width:200px;border:1px solid #ccc;border-radius:5px;" />
          `;
          checklistData[idx].image = e.target.result;
        };
        reader.readAsDataURL(file);
      });
    });

    // Submit button click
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

          // Simulate submission delay
          setTimeout(() => {
            Swal.close();
            Swal.fire({
              icon: "success",
              title: "Submitted Successfully!",
              text: "Checklist has been saved successfully.",
              confirmButtonColor: "#3085d6"
            }).then(() => {
              checklistForm.submit();
            });
          }, 1000);
        }
      });
    });
  }

  // Render only the current checklist item
  function renderChecklistItem() {
    checklistItems.forEach((_, i) => {
      document.getElementById(`checklist_${i}`).style.display = i === checklistIndex ? "block" : "none";
    });
    submitBtn.style.display = checklistIndex === checklistItems.length - 1 ? "inline-block" : "none";
  }

});
