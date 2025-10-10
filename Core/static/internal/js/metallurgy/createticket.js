document.addEventListener("DOMContentLoaded", function () {
  flatpickr("#date", {
    dateFormat: "Y-m-d",
    allowInput: true,
  });
});

// Set download link when QR is available
const qrBase64 = "{{ qr_base64|default:'' }}";
if (qrBase64) {
  const downloadLink = document.getElementById("downloadBtn");
  downloadLink.href = "data:image/png;base64," + qrBase64;
}

function printQR() {
  const qrContent = document.getElementById("qr-code-box").innerHTML;
  const printWindow = window.open("", "", "height=400,width=400");
  printWindow.document.write(
    '<html><head><title>Print QR</title></head><body style="text-align:center;">'
  );
  printWindow.document.write(qrContent);
  printWindow.document.write("</body></html>");
  printWindow.document.close();
  printWindow.focus();
  printWindow.print();
  printWindow.close();
}
