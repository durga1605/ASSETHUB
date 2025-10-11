$(document).ready(function () {
  $("#assetsTable").DataTable();
});

document.addEventListener("DOMContentLoaded", function () {
  const installDateInput = document.getElementById("install_date");
  const initialMaintDateInput = document.getElementById("maint_date");
  const nextMaintDateInput = document.getElementById("maintenance_date");
  const form = document.getElementById("assetForm");

  // Flatpickr Initialization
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

  // Prevent Enter key submission
  form.addEventListener("keydown", function (event) {
    if (event.key === "Enter" && event.target.tagName !== "TEXTAREA") {
      event.preventDefault();
    }
  });

  // Delete Confirmation
  const deleteButtons = document.querySelectorAll(".delete-btn");
  deleteButtons.forEach(function (btn) {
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

  document
    .querySelector('button[type="submit"]')
    .addEventListener("click", function (e) {
      e.preventDefault();

      if (!form.checkValidity()) {
        form.reportValidity();
        return;
      }

      const installStr = installDateInput.value;
      const maintStr = initialMaintDateInput.value;
      const nextStr = nextMaintDateInput.value;

      const install = installStr ? new Date(installStr) : null;
      const maint = maintStr ? new Date(maintStr) : null;
      const nextMaint = nextStr ? new Date(nextStr) : null;

      const minPower = parseFloat(document.getElementById("min_power").value);
      const maxPower = parseFloat(document.getElementById("max_power").value);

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

      if (!isNaN(minPower) && !isNaN(maxPower) && minPower >= maxPower) {
        Swal.fire({
          icon: "error",
          title: "Invalid Power Values",
          text: "Maximum Power must be greater than Minimum Power.",
          confirmButtonColor: "#d33",
        });
        return;
      }

      // All checks passed — show confirmation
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
          form.submit();
        }
      });
    });
});

$(document).ready(function() {

  // Show QR modal
  $(document).on('click', '.qr-icon', function() {
    const id = $(this).data('id');
    const src = $(this).data('src');

    // Update image and text
    $('#qrImage').attr('src', src);
    $('#qrAssetId').text(id);

    // Update modal buttons dynamically
    $('#printQR').data('asset-id', id);
    $('#downloadQR').data('asset-id', id);
    $('#downloadQR').data('filename', id + '_QR.png');

    $('#qrModal').modal('show');
  });

  // Print QR with Asset ID
  $('#printQR').click(function() {
    const qrSrc = $('#qrImage').attr('src');
    const assetId = $(this).data('asset-id');
    const printWindow = window.open('', '', 'height=400,width=400');
    printWindow.document.write(`
      <div style="text-align:center; font-family:Arial;">
        <img src="${qrSrc}" width="200" height="200"><br>
        <span style="margin-top:10px; display:block; font-size:16px;">${assetId}</span>
      </div>
    `);
    printWindow.document.close();
    printWindow.focus();
    printWindow.print();
  });

  // Download QR with Asset ID as filename
  $('#downloadQR').click(function() {
    const qrImg = $('#qrImage')[0]; // your QR image element
    const assetId = $(this).data('asset-id');

    if (!qrImg) {
        alert("QR image not found!");
        return;
    }

    // Create canvas
    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d');

    canvas.width = qrImg.naturalWidth;
    canvas.height = qrImg.naturalHeight + 40; // extra space for text

    // Draw QR image
    ctx.drawImage(qrImg, 0, 0);

    // Draw Machine ID below QR
    ctx.fillStyle = "#000";
    ctx.font = "20px Arial";
    ctx.textAlign = "center";
    ctx.fillText(assetId, canvas.width / 2, canvas.height - 10);

    // Trigger download
    const link = document.createElement('a');
    link.href = canvas.toDataURL('image/png');
    link.download = `${assetId}_QR.png`;
    link.click();
});

});
