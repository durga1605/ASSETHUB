$(document).ready(function () {
  $("#machinetable").DataTable();

  const qrModalEl = document.getElementById("qrModal");
  const qrModal = qrModalEl ? new bootstrap.Modal(qrModalEl) : null;

  // View QR
  $("#machinetable").on("click", ".view-qr-btn", function (e) {
    e.preventDefault();

    const machineUniqueId = this.dataset.machineUniqueId;
    const qrUrl = this.dataset.qr;

    // Set Machine Unique ID
    document.getElementById("modalMachineUniqueId").textContent =
      machineUniqueId;

    // Set QR image
    document.getElementById("modalQrImg").src = qrUrl;

    // Set download
    document.getElementById("downloadQrBtn").href = qrUrl;
    document.getElementById("downloadQrBtn").download =
      `QR_${machineUniqueId}.png`;

    // Close dropdown if opened
    const dropdown = this.closest(".dropdown");

    if (dropdown) {
      const toggle = dropdown.querySelector('[data-bs-toggle="dropdown"]');

      if (toggle) {
        bootstrap.Dropdown.getOrCreateInstance(toggle).hide();
      }
    }

    // Show QR modal
    if (qrModal) {
      qrModal.show();
    }
  });

  // Delete machine
  $("#machinetable").on("click", ".delete-btn", function (e) {
    e.preventDefault();

    if (confirm("Delete this machine?")) {
      window.location.href = this.dataset.url;
    }
  });

  // Print QR
  const printQrBtn = document.getElementById("printQrBtn");

  if (printQrBtn) {
    printQrBtn.addEventListener("click", function () {
      const qrHtml = document.getElementById("modalQrBox").innerHTML;

      const machineUniqueId = document.getElementById(
        "modalMachineUniqueId",
      ).textContent;

      const win = window.open("", "", "width=600,height=600");

      win.document.write(`
                <html>
                    <head>
                        <title>Print QR</title>
                    </head>

                    <body style="text-align:center;font-family:Arial;">

                        <h3>
                            Machine Unique ID : ${machineUniqueId}
                        </h3>

                        ${qrHtml}

                    </body>
                </html>
            `);

      win.document.close();
      win.focus();
      win.print();
      win.close();
    });
  }
});
