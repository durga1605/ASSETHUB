const input = document.getElementById("machineQR");
const form = document.getElementById("scanForm");
const scanBtn = document.getElementById("scanMachineBtn");
const qrReaderDiv = document.getElementById("qr-reader");

let scanTimer = null;
let html5QrCode = null;

/* ✅ WIRED SCANNER AUTO SUBMIT (ENTER key) */
input.addEventListener("keydown", function (e) {
  if (e.key === "Enter") {
    e.preventDefault();

    if (input.value.trim() !== "") {
      form.submit();
    }
  }
});

/* keep focus for scanner */
window.onload = () => input.focus();

/* ✅ CAMERA SCAN BUTTON */
scanBtn.addEventListener("click", function () {
  qrReaderDiv.style.display = "block";

  if (!html5QrCode) {
    html5QrCode = new Html5Qrcode("qr-reader");
  }

  html5QrCode.start(
    { facingMode: "environment" },
    { fps: 10, qrbox: 250 },
    (decodedText) => {
      input.value = decodedText;

      // force input update
      input.dispatchEvent(new Event("input", { bubbles: true }));

      html5QrCode.stop().then(() => {
        qrReaderDiv.style.display = "none";
        form.submit();
      });
    },
  );
});
