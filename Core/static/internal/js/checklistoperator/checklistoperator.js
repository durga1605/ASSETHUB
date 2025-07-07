let checklistIndex = 0;
let checklistItems = [];
let checklistData = [];

document.addEventListener("DOMContentLoaded", function () {
  const proceedBtn = document.getElementById("proceedBtn");
  const submitBtn = document.getElementById("submitBtn");

  proceedBtn.addEventListener("click", function () {
    const operatorQR = document.getElementById("operatorQR").value.trim();
    const machineQR = document.getElementById("machineQR").value.trim();

    if (!operatorQR || !machineQR) {
      alert("Please fill in both QR codes.");
      return;
    }

    fetch(`/get_machine_details/?qr=${machineQR}`)
      .then((response) => response.json())
      .then((data) => {
        if (data.success) {
          document.getElementById("qrSection").style.display = "none";
          document.getElementById("checklistForm").style.display = "block";
          document.getElementById(
            "machineHeader"
          ).innerText = `Checklist for: ${data.machine_id} (${data.machine_type})`;
          document.getElementById("hiddenOperatorQR").value = operatorQR;
          document.getElementById("hiddenMachineQR").value = machineQR;

          checklistData = new Array(data.checklist_labels.length)
            .fill()
            .map(() => ({ value: "", image: null }));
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
                                    <div class="mb-3 border p-3 rounded bg-light">
                                        <label>Checklist Label</label>
                                        <input type="text" name="label_${index}" class="form-control" value="${label}" readonly />
                                    
                                        ${
                                          imageUrl
                                            ? `<div class="mt-2"><img src="${imageUrl}" alt="Reference" style="max-height: 150px; border-radius: 5px; border: 1px solid #ccc;" /></div>`
                                            : ""
                                        }
                                    
                                        <label class="mt-2">Value</label>
                                        <input type="text" name="value_${index}" class="form-control" required />
                                    
                                        <label class="mt-2">Image</label>
                                        <input type="file" name="image_${index}" class="form-control" accept="image/*" data-preview="preview_${index}" />
                                    
                                        <div id="preview_${index}" class="mt-2 image-preview"></div>
                                    
                                        <div class="mt-4 d-flex justify-content-between">
                                            ${
                                              !isFirst
                                                ? `<button class="btn btn-secondary prevBtn">Previous</button>`
                                                : `<div></div>`
                                            }
                                            ${
                                              !isLast
                                                ? `<button class="btn btn-primary nextBtn" disabled>Next</button>`
                                                : `<div></div>`
                                            }
                                        </div>
                                    </div>
                                `;
            checklistStepper.appendChild(stepDiv);
          });

          attachEventListeners();
          renderChecklistItem();
        } else {
          alert("Machine not found.");
        }
      });
  });

  function attachEventListeners() {
    document
      .querySelectorAll("input[type='text'][name^='value_']")
      .forEach((input, index) => {
        input.addEventListener("input", () => {
          const nextBtn = input
            .closest(".checklist-step")
            .querySelector(".nextBtn");
          if (nextBtn) {
            nextBtn.disabled = !input.value.trim();
          }
        });
      });

    document.querySelectorAll(".nextBtn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const input = btn
          .closest(".checklist-step")
          .querySelector(`input[name='value_${checklistIndex}']`);
        if (!input.value.trim()) {
          alert("Please enter a value before continuing.");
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

    document.querySelectorAll("input[type='file']").forEach((fileInput) => {
      fileInput.addEventListener("change", (event) => {
        const previewId = event.target.dataset.preview;
        previewImage(event, previewId);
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

  function previewImage(event, previewId) {
    const file = event.target.files[0];
    const reader = new FileReader();

    reader.onload = function (e) {
      document.getElementById(previewId).innerHTML = `
                    <p class="mb-1"><strong>Selected File:</strong> ${file.name}</p>
                    <img src="${e.target.result}" alt="Preview" style="max-width: 100%; border: 1px solid #ccc; border-radius: 5px;" />
                `;
      checklistData[checklistIndex].image = e.target.result;
    };

    if (file) {
      reader.readAsDataURL(file);
    }
  }
});
