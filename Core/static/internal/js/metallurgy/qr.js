document
  .getElementById("printTicketQr")
  ?.addEventListener("click", function () {
    const qrImage = document.getElementById("ticketQrImg");
    const partInfo = this.getAttribute("data-part-info");

    const win = window.open("", "_blank");
    win.document.write(`
        <html>
        <head>
            <title>Print QR</title>
            <style>
                @media print {
                    body { text-align: center; margin: 0; padding: 0; }
                    img { width: 5cm; height: 5cm; margin-top: 1cm; }
                    .info { font-size: 14pt; margin-top: 0.5cm; }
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
document
  .getElementById("downloadTicketQr")
  ?.addEventListener("click", function () {
    const qrImage = document.getElementById("ticketQrImg");
    const partInfo = this.getAttribute("data-part-info");

    // File name (can stay same as before)
    const fileName = `QR_{{ ticket.reference_no }}.png`;

    // Canvas size (QR + text space)
    const dpi = 96; // standard DPI
    const cmToPx = (cm) => (cm * dpi) / 2.54;
    const qrSize = cmToPx(4); // QR size = 4 cm
    const textHeight = 40; // space for text
    const canvas = document.createElement("canvas");

    canvas.width = qrSize;
    canvas.height = qrSize + textHeight;

    const ctx = canvas.getContext("2d");

    // Draw QR (centered horizontally)
    ctx.drawImage(qrImage, 0, 0, qrSize, qrSize);

    // Draw part info text below QR
    ctx.font = "bold 12px Arial";
    ctx.fillStyle = "black";
    ctx.textAlign = "center";
    ctx.fillText(partInfo, qrSize / 2, qrSize + 25);

    // Download image
    const link = document.createElement("a");
    link.download = fileName;
    link.href = canvas.toDataURL("image/png");
    link.click();
  });
