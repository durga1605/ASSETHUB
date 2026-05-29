$(document).ready(function () {
  $("#machinetable").DataTable();

  const qrModalEl = document.getElementById("qrModal");
  const qrModal = qrModalEl ? new bootstrap.Modal(qrModalEl) : null;

  $("#machinetable").on("click", ".view-qr-btn", function (e) {
    e.preventDefault();
    const uin = this.dataset.uin;
    const qrUrl = this.dataset.qr;

    document.getElementById("modalUin").textContent = uin;
    document.getElementById("modalQrImg").src = qrUrl;
    document.getElementById("downloadQrBtn").href = qrUrl;
    document.getElementById("downloadQrBtn").download = `QR_${uin}.png`;

    const dropdown = this.closest(".dropdown");
    if (dropdown) {
      const toggle = dropdown.querySelector('[data-bs-toggle="dropdown"]');
      if (toggle) {
        bootstrap.Dropdown.getOrCreateInstance(toggle).hide();
      }
    }

    if (qrModal) {
      qrModal.show();
    }
  });

  $("#machinetable").on("click", ".delete-btn", function (e) {
    e.preventDefault();
    if (confirm("Delete this machine?")) {
      window.location.href = this.dataset.url;
    }
  });

  const printQrBtn = document.getElementById("printQrBtn");
  if (printQrBtn) {
    printQrBtn.addEventListener("click", function () {
      const qrHtml = document.getElementById("modalQrBox").innerHTML;
      const uin = document.getElementById("modalUin").textContent;

      const win = window.open("", "", "width=600,height=600");
      win.document.write(`
            <html>
                <head><title>Print QR</title></head>
                <body style="text-align:center;font-family:Arial;">
                    <h3>UIN No : ${uin}</h3>
                    ${qrHtml}
                </body>
            </html>
        `);
      win.document.close();
      win.print();
      win.close();
    });
  }
});
