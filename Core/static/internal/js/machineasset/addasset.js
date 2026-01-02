$(document).ready(function () {
  $("#assetsTable").DataTable();
});

/* =========================================================
   MAIN DOM READY
========================================================= */
document.addEventListener("DOMContentLoaded", function () {
  const form = document.getElementById("assetForm");
  if (!form) return;

  const installDateInput = document.getElementById("install_date");
  const initialMaintDateInput = document.getElementById("maint_date");
  const nextMaintDateInput = document.getElementById("maintenance_date");

  const fileInput = document.getElementById("fileInput");
  const finalFilesInput = document.getElementById("finalFiles");
  const fileList = document.getElementById("fileList");

  /* ===============================
     FLATPICKR
  ================================ */
  flatpickr("#install_date", {
    dateFormat: "Y-m-d",
    allowInput: true,
    onChange: function (selectedDates, dateStr) {
      initialMaintDateInput.min = dateStr;
      nextMaintDateInput.min = "";
    },
  });

  flatpickr("#maint_date", {
    dateFormat: "Y-m-d",
    allowInput: true,
    onChange: function (selectedDates, dateStr) {
      nextMaintDateInput.min = dateStr;
    },
  });

  flatpickr("#maintenance_date", {
    dateFormat: "Y-m-d",
    allowInput: true,
  });

  /* ===============================
     PREVENT ENTER SUBMIT
  ================================ */
  form.addEventListener("keydown", function (event) {
    if (event.key === "Enter" && event.target.tagName !== "TEXTAREA") {
      event.preventDefault();
    }
  });

  /* ===============================
     FILE UPLOAD + PREVIEW
  ================================ */
  let dataTransfer = new DataTransfer();

  fileInput.addEventListener("change", function () {
    Array.from(this.files).forEach((file) => {
      dataTransfer.items.add(file);
      renderFile(file);
    });
    finalFilesInput.files = dataTransfer.files;
    fileInput.value = "";
  });

  function renderFile(file) {
    const div = document.createElement("div");
    div.className = "file-item";

    let previewHtml = "";

    if (file.type.startsWith("image/")) {
      const imgURL = URL.createObjectURL(file);
      previewHtml = `
        <div class="preview-thumb">
          <img src="${imgURL}" alt="preview">
          <span>${file.name}</span>
        </div>
      `;
    } else if (file.type === "application/pdf") {
      const pdfURL = URL.createObjectURL(file);
      previewHtml = `
        <div class="preview-thumb">
          <i class="bi bi-file-earmark-pdf-fill text-danger fs-4"></i>
          <a href="${pdfURL}" target="_blank">${file.name}</a>
        </div>
      `;
    }

    div.innerHTML = `
      ${previewHtml}
      <button type="button" class="remove-btn">&times;</button>
    `;

    div.querySelector(".remove-btn").onclick = function () {
      removeFile(file, div);
    };

    fileList.appendChild(div);
  }

  function removeFile(file, element) {
    const newDT = new DataTransfer();
    Array.from(dataTransfer.files).forEach((f) => {
      if (f !== file) newDT.items.add(f);
    });
    dataTransfer = newDT;
    finalFilesInput.files = dataTransfer.files;
    element.remove();
  }

  /* ===============================
     DELETE CONFIRMATION
  ================================ */
  document.querySelectorAll(".delete-btn").forEach(function (btn) {
    btn.addEventListener("click", function (e) {
      e.preventDefault();
      const url = btn.getAttribute("data-confirm-url");

      Swal.fire({
        title: "Are you sure?",
        text: "This asset will be permanently deleted.",
        icon: "warning",
        showCancelButton: true,
        confirmButtonColor: "#d33",
        cancelButtonColor: "#3085d6",
        confirmButtonText: "Yes, delete it!",
      }).then((result) => {
        if (result.isConfirmed) {
          window.location.href = url;
        }
      });
    });
  });

  /* ===============================
     FORM SUBMIT (ALL VALIDATIONS)
  ================================ */
  form.addEventListener("submit", function (e) {
    e.preventDefault(); // 🔴 critical

    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }

    const install = installDateInput.value
      ? new Date(installDateInput.value)
      : null;
    const maint = initialMaintDateInput.value
      ? new Date(initialMaintDateInput.value)
      : null;
    const nextMaint = nextMaintDateInput.value
      ? new Date(nextMaintDateInput.value)
      : null;

    const minPower = parseFloat(document.getElementById("min_power").value);
    const maxPower = parseFloat(document.getElementById("max_power").value);

    /* ---- Date validation ---- */
    if (maint && install && maint <= install) {
      Swal.fire({
        icon: "error",
        title: "Invalid Date",
        text: "Initial Maintenance Date must be after Installation Date.",
        confirmButtonColor: "#d33",
      });
      return;
    }

    if (nextMaint && maint && nextMaint <= maint) {
      Swal.fire({
        icon: "error",
        title: "Invalid Date",
        text: "Next Maintenance Date must be after Initial Maintenance Date.",
        confirmButtonColor: "#d33",
      });
      return;
    }

    /* ---- Power validation ---- */
    if (!isNaN(minPower) && !isNaN(maxPower) && minPower >= maxPower) {
      Swal.fire({
        icon: "error",
        title: "Invalid Power Values",
        text: "Maximum Power must be greater than Minimum Power.",
        confirmButtonColor: "#d33",
      });
      return;
    }

    /* ---- File count validation ---- */
    const fileCount = finalFilesInput.files.length;
    const minRequired = 6;

    if (fileCount < minRequired) {
      Swal.fire({
        icon: "warning",
        title: "Minimum documents required",
        html: `
          You have uploaded <b>${fileCount}</b> document(s).<br>
          Please upload at least <b>${minRequired}</b> documents.
        `,
        confirmButtonColor: "#0d6efd",
      });
      return;
    }

    /* ---- Final confirmation ---- */
    Swal.fire({
      title: "Are you sure?",
      text: "Do you want to submit this form?",
      icon: "question",
      showCancelButton: true,
      confirmButtonColor: "#3085d6",
      cancelButtonColor: "#d33",
      confirmButtonText: "Yes, submit it!",
      cancelButtonText: "Cancel",
    }).then((result) => {
      if (result.isConfirmed) {
        form.submit(); // ✅ submit once, at the very end
      }
    });
  });
});

/* =========================================================
   QR MODAL LOGIC
========================================================= */
$(document).ready(function () {
  $(document).on("click", ".qr-icon", function () {
    const id = $(this).data("id");
    const src = $(this).data("src");

    $("#qrImage").attr("src", src);
    $("#qrAssetId").text(id);

    $("#printQR").data("asset-id", id);
    $("#downloadQR").data("asset-id", id);

    $("#qrModal").modal("show");
  });

  $("#printQR").click(function () {
    const qrSrc = $("#qrImage").attr("src");
    const assetId = $(this).data("asset-id");

    const printWindow = window.open("", "", "height=400,width=400");
    printWindow.document.write(`
      <div style="text-align:center; font-family:Arial;">
        <img src="${qrSrc}" width="200"><br>
        <span style="font-size:16px;">${assetId}</span>
      </div>
    `);
    printWindow.document.close();
    printWindow.focus();
    printWindow.print();
  });

  $("#downloadQR").click(function () {
    const qrImg = $("#qrImage")[0];
    const assetId = $(this).data("asset-id");

    const canvas = document.createElement("canvas");
    const ctx = canvas.getContext("2d");

    canvas.width = qrImg.naturalWidth;
    canvas.height = qrImg.naturalHeight + 40;

    ctx.drawImage(qrImg, 0, 0);
    ctx.font = "20px Arial";
    ctx.textAlign = "center";
    ctx.fillText(assetId, canvas.width / 2, canvas.height - 10);

    const link = document.createElement("a");
    link.href = canvas.toDataURL("image/png");
    link.download = `${assetId}_QR.png`;
    link.click();
  });
});
