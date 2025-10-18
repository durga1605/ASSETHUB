$(document).ready(function () {
  $("#qrReferenceTable").DataTable();
});
document.addEventListener("DOMContentLoaded", function () {
  document.querySelectorAll(".print-btn").forEach((button) => {
    button.addEventListener("click", function () {
      const imageId = this.getAttribute("data-img-id");
      const partInfo = this.getAttribute("data-part-info"); // "12345 - Widget"
      const qrImage = document.getElementById(imageId);
      if (!qrImage) return;

      const win = window.open("", "_blank");
      win.document.write(`
                <html>
                <head>
                    <title>Print QR</title>
                    <style>
                        @media print {
                            body {
                                text-align: center;
                                margin: 0;
                                padding: 0;
                            }
                            img {
                                width: 5cm;
                                height: 5cm;
                                margin-top: 1cm;
                            }
                            .info {
                                font-size: 14pt;
                                margin-top: 0.5cm;
                            }
                        }
                    </style>
                </head>
                <body>
                    <img src="${qrImage.src}" />
                    <div class="info"><strong>${partInfo}</strong></div>
                </body>
                </html>
            `);
      win.document.close();
      win.focus();
      win.print();
      win.close();
    });
  });
});
