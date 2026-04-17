$(document).ready(function () {
  $("#machinetable").DataTable();
});
document.addEventListener("DOMContentLoaded", function () {
  const qrModal = new bootstrap.Modal(document.getElementById("qrModal"));

  document.querySelectorAll(".view-qr-btn").forEach((btn) => {
    btn.addEventListener("click", function () {
      const uin = this.dataset.uin;
      const qrUrl = this.dataset.qr;

      document.getElementById("modalUin").textContent = uin;
      document.getElementById("modalQrImg").src = qrUrl;
      document.getElementById("downloadQrBtn").href = qrUrl;
      document.getElementById("downloadQrBtn").download = `QR_${uin}.png`;

      qrModal.show();
    });
  });

  document.getElementById("printQrBtn").addEventListener("click", function () {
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

  document.querySelectorAll(".delete-btn").forEach((btn) => {
    btn.addEventListener("click", function () {
      if (confirm("Delete this machine?")) {
        const url = this.dataset.url;
        window.location.href = url;
      }
    });
  });
});
