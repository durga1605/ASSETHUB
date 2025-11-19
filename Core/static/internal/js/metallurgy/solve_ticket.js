document.addEventListener("DOMContentLoaded", function () {
  const qrInput = document.getElementById("qr-input");
  let scanTimeout = null;

  // Maintain focus on QR input unless user is interacting
  setInterval(() => {
    if (
      document.activeElement.tagName !== "SELECT" &&
      document.activeElement.tagName !== "INPUT" &&
      document.activeElement !== qrInput
    ) {
      qrInput.focus();
    }
  }, 500);

  qrInput.addEventListener("input", function () {
    clearTimeout(scanTimeout);
    scanTimeout = setTimeout(() => {
      const value = qrInput.value.trim();
      if (!value) return;

      let finalUrl = "";
      if (value.includes("/metallurgy/fill/")) {
        finalUrl = value;
      } else if (value.startsWith("http://") || value.startsWith("https://")) {
        finalUrl = value;
      } else {
        const baseUrl = window.location.origin;
        finalUrl = `${baseUrl}/metallurgy/fill/${value}/`;
      }

      window.location.href = finalUrl;
      qrInput.value = "";
    }, 200);
  });
});
