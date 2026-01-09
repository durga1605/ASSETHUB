function styleAddButton(btn) {
  btn.style.backgroundColor = "#bde268";
  btn.style.borderColor = "#bde268";
  btn.style.color = "#000";
}

document.addEventListener("DOMContentLoaded", function () {
  document.querySelectorAll(".addRow").forEach(styleAddButton);
});

document.addEventListener("DOMContentLoaded", function () {
  const nextBtn = document.getElementById("nextStepBtn");
  const backBtn = document.getElementById("backStepBtn");

  if (nextBtn) {
    nextBtn.addEventListener("click", function () {
      document.getElementById("step1").style.display = "none";
      document.getElementById("step2").style.display = "block";
    });
  }

  if (backBtn) {
    backBtn.addEventListener("click", function () {
      document.getElementById("step2").style.display = "none";
      document.getElementById("step1").style.display = "block";
    });
  }
});

document.addEventListener("click", function (e) {
  /* ---------- ADD ROW ---------- */
  if (e.target.classList.contains("addRow")) {
    const wrapper = document.getElementById("keyValueWrapper");
    const firstSelect = wrapper.querySelector('select[name="key[]"]');
    const selectHTML = firstSelect.innerHTML;

    // Hide + button on all rows
    wrapper.querySelectorAll(".addRow").forEach((btn) => {
      btn.style.display = "none";
    });

    let row = `
    <div class="row mb-2 key-row">
        <div class="col-md-5">
            <select name="key[]" class="form-select slim-key" required>
                ${selectHTML}
            </select>
        </div>

        <div class="col-md-5">
            <input type="text"
                name="value[]"
                class="form-control"
                placeholder="Value"
                required>
        </div>

        <div class="col-md-2 d-flex gap-1">
            <button type="button"
                    class="btn btn-sm addRow fw-bold">+</button>
            <button type="button"
                    class="btn btn-danger btn-sm removeRow">−</button>
        </div>
    </div>`;

    wrapper.insertAdjacentHTML("beforeend", row);
    const newRow = wrapper.querySelector(".key-row:last-child");
    initSlimSelect(newRow);
    const newAddBtn = wrapper.querySelector(".key-row:last-child .addRow");
    styleAddButton(newAddBtn);
  }

  if (e.target.classList.contains("removeRow")) {
    const wrapper = document.getElementById("keyValueWrapper");
    const rows = wrapper.querySelectorAll(".key-row");

    if (rows.length === 1) {
      Swal.fire({
        icon: "warning",
        title: "Action not allowed",
        text: "At least one machine detail row is required.",
        confirmButtonColor: "#bde268",
      });
      return;
    }

    e.target.closest(".key-row").remove();
    updateSlimSelectOptions();
    const remainingRows = wrapper.querySelectorAll(".key-row");
    const lastAddBtn =
      remainingRows[remainingRows.length - 1].querySelector(".addRow");

    lastAddBtn.style.display = "inline-block";
    styleAddButton(lastAddBtn);
  }
});

const uploadedFiles = {};

document.addEventListener("click", function (e) {
  if (e.target.classList.contains("doc-upload-btn")) {
    const key = e.target.dataset.key;
    document.getElementById(`file_${key}`).click();
  }
});

document.addEventListener("change", function (e) {
  if (e.target.type === "file" && e.target.id.startsWith("file_")) {
    const key = e.target.id.replace("file_", "");
    const files = e.target.files;

    if (!uploadedFiles[key]) {
      uploadedFiles[key] = [];
    }

    for (let i = 0; i < files.length; i++) {
      uploadedFiles[key].push(files[i]);
    }

    renderFileList(key);

    e.target.value = "";
  }
});

function renderFileList(key) {
  const list = document.getElementById(`list_${key}`);
  list.innerHTML = "";

  uploadedFiles[key].forEach((file, index) => {
    const li = document.createElement("li");
    li.classList.add("d-flex", "align-items-center", "gap-2");

    // 🔹 Bullet + file name
    const nameSpan = document.createElement("span");
    nameSpan.innerHTML = "&bull; " + file.name;
    nameSpan.style.flex = "1";

    /* Preview button */
    const previewBtn = document.createElement("button");
    previewBtn.type = "button";
    previewBtn.className = "btn btn-sm";
    previewBtn.style.padding = "2px 6px";

    /* 👁 icon wrapped in span */
    previewBtn.innerHTML = `<span class="preview-eye">👁</span>`;

    /* Style ONLY the icon (not the button) */
    const eyeSpan = previewBtn.querySelector(".preview-eye");
    eyeSpan.style.fontSize = "18px";
    eyeSpan.style.lineHeight = "1";

    /* Click action */
    previewBtn.onclick = () => {
      const url = URL.createObjectURL(file);
      window.open(url, "_blank");
    };

    // Remove button
    const removeBtn = document.createElement("button");
    removeBtn.type = "button";
    removeBtn.className = "btn btn-sm btn-danger";
    removeBtn.textContent = "✖";

    removeBtn.onclick = () => {
      uploadedFiles[key].splice(index, 1);
      renderFileList(key);
    };

    li.appendChild(nameSpan);
    li.appendChild(previewBtn);
    li.appendChild(removeBtn);

    list.appendChild(li);
  });
}

document.getElementById("machineForm").addEventListener("submit", function (e) {
  e.preventDefault();

  const formData = new FormData(this);

  for (const key in uploadedFiles) {
    uploadedFiles[key].forEach((file) => {
      formData.append(key, file);
    });
  }

  fetch(this.action, {
    method: "POST",
    body: formData,
  }).then(() => {
    window.location.href = "{% url 'machine_master_list' %}";
  });
  const rows = document.querySelectorAll("#keyValueWrapper .key-row");

  if (rows.length === 0) {
    e.preventDefault();
    Swal.fire({
      icon: "error",
      title: "Missing Details",
      text: "Please add at least one machine detail before submitting.",
      confirmButtonColor: "#bde268",
    });
    return;
  }
});
let slimInstances = [];

function initSlimSelect(context = document) {
  context.querySelectorAll(".slim-key").forEach((select) => {
    if (!select.slim) {
      const slim = new SlimSelect({
        select: select,
        placeholder: "Select Field",
        allowDeselect: true,
        deselectLabel: "<span>✖</span>",
        onChange: () => {
          updateSlimSelectOptions();
        },
      });

      slimInstances.push(slim);
    }
  });

  updateSlimSelectOptions();
}

document.addEventListener("DOMContentLoaded", function () {
  initSlimSelect();
});

function updateSlimSelectOptions() {
  // Collect all selected values
  const selectedValues = Array.from(document.querySelectorAll(".slim-key"))
    .map((select) => select.value)
    .filter((val) => val !== "");

  slimInstances.forEach((instance) => {
    const selectEl = instance.select.select;
    const currentValue = selectEl.value; // 🔥 preserve current selection

    const data = Array.from(selectEl.options).map((opt) => ({
      text: opt.text,
      value: opt.value,
      disabled:
        selectedValues.includes(opt.value) && opt.value !== currentValue, // keep current value enabled
    }));

    instance.setData(data);

    // 🔥 Restore selected value
    if (currentValue) {
      instance.setSelected(currentValue);
    }
  });
}
