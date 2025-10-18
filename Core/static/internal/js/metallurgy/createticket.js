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

document.addEventListener("DOMContentLoaded", function () {
  const form = document.querySelector("form"); // Adjust if needed

  form.addEventListener("submit", function (e) {
    const surfaceMin = parseFloat(
      document.querySelector("[name='spec_surface_min']").value
    );
    const surfaceMax = parseFloat(
      document.querySelector("[name='spec_surface_max']").value
    );
    const coreMin = parseFloat(
      document.querySelector("[name='spec_core_min']").value
    );
    const coreMax = parseFloat(
      document.querySelector("[name='spec_core_max']").value
    );
    const ecdMin = parseFloat(
      document.querySelector("[name='spec_casedepth_min']").value
    );
    const ecdMax = parseFloat(
      document.querySelector("[name='spec_casedepth_max']").value
    );

    let errorMessage = "";

    if (!isNaN(surfaceMin) && !isNaN(surfaceMax) && surfaceMin > surfaceMax) {
      errorMessage += "Surface Min cannot be greater than Max.<br>";
    }
    if (!isNaN(coreMin) && !isNaN(coreMax) && coreMin > coreMax) {
      errorMessage += "Core Min cannot be greater than Max.<br>";
    }
    if (!isNaN(ecdMin) && !isNaN(ecdMax) && ecdMin > ecdMax) {
      errorMessage += "ECD Min cannot be greater than Max.<br>";
    }

    if (errorMessage) {
      e.preventDefault();
      Swal.fire({
        icon: "error",
        title: "Invalid Spec Range",
        html: errorMessage,
        confirmButtonColor: "#d33",
      });
    }
  });
});
