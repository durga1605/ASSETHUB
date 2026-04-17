document.addEventListener("DOMContentLoaded", function () {
  document
    .querySelectorAll(".qr-success-message")
    .forEach(function (messageEl) {
      const messageText = messageEl.textContent.trim();
      if (messageText) {
        Swal.fire({
          icon: "success",
          title: "Success",
          text: messageText,
          timer: 2000,
          showConfirmButton: false,
        });
      }
    });

  const printQrBtn = document.getElementById("printQrBtn");
  if (!printQrBtn) {
    return;
  }

  printQrBtn.addEventListener("click", function () {
    const qrSection = document.getElementById("qrSection");
    if (!qrSection) {
      return;
    }

    const masterId = printQrBtn.dataset.masterId || "";
    const qrHtml = qrSection.innerHTML;

    const win = window.open("", "", "width=600,height=600");
    win.document.write(`
            <html>
                <head>
                    <title>Print QR</title>
                </head>
                <body style="text-align:center;">
                    <h3>UIN : ${masterId}</h3>
                    ${qrHtml}
                </body>
            </html>
        `);
    win.document.close();
    win.focus();
    win.print();
    win.close();
  });
});
