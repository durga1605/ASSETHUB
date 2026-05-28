document.addEventListener("DOMContentLoaded", function () {
  // Bootstrap tooltip initialization
  var tooltipTriggerList = [].slice.call(
    document.querySelectorAll('[data-bs-toggle="tooltip"]'),
  );
  tooltipTriggerList.forEach(function (tooltipTriggerEl) {
    new bootstrap.Tooltip(tooltipTriggerEl);
  });

  const deleteBtn = document.querySelector(".delete-btn");
  const csrfToken = document.getElementById("csrfToken").value;

  if (deleteBtn) {
    deleteBtn.addEventListener("click", function () {
      const deleteUrl = this.dataset.url;

      Swal.fire({
        title: "Are you sure?",
        text: "This service request will be permanently deleted.",
        icon: "warning",
        showCancelButton: true,
        confirmButtonColor: "#d33",
        cancelButtonColor: "#3085d6",
        confirmButtonText: "Yes, delete it!",
      }).then((result) => {
        if (result.isConfirmed) {
          fetch(deleteUrl, {
            method: "POST",
            headers: {
              "X-CSRFToken": csrfToken,
            },
          })
            .then((response) => {
              if (response.redirected) {
                window.location.href = response.url;
              } else {
                Swal.fire({
                  icon: "error",
                  title: "Deletion Failed",
                  text: "Error deleting service request.",
                });
              }
            })
            .catch((error) => {
              console.error("Deletion error:", error);
              Swal.fire({
                icon: "error",
                title: "Error",
                text: "Something went wrong while deleting the request.",
              });
            });
        }
      });
    });
  }
});

document.addEventListener("DOMContentLoaded", function () {
  // Re-initialize tooltips (if needed elsewhere)
  const tooltipTriggerList = [].slice.call(
    document.querySelectorAll('[data-bs-toggle="tooltip"]'),
  );
  tooltipTriggerList.map(function (tooltipTriggerEl) {
    return new bootstrap.Tooltip(tooltipTriggerEl);
  });
});

document.addEventListener("DOMContentLoaded", function () {
  // Load QR code when a View QR Code link is clicked
  const qrLinks = document.querySelectorAll(".view-qr-link");
  qrLinks.forEach((link) => {
    link.addEventListener("click", function () {
      const serviceId = this.getAttribute("data-service-id");
      const qrUrl = `/generate_qrcode/${serviceId}/?v=${Date.now()}`;
      document.getElementById("qrImagePreview").src = qrUrl;
    });
  });

  // Print QR Code on button click
  const printBtn = document.getElementById("printQrBtn");
  if (printBtn) {
    printBtn.addEventListener("click", function () {
      const qrSrc = document.getElementById("qrImagePreview").src;
      const printWindow = window.open("", "_blank");
      printWindow.document.write(`
        <html>
          <head><title>Print QR Code</title></head>
          <body style="text-align:center;padding:20px;">
            <img src="${qrSrc}" style="max-height:200px;">
            <script>window.onload = () => window.print();<\/script>
          </body>
        </html>
      `);
      printWindow.document.close();
    });
  }
});

document.addEventListener("DOMContentLoaded", function () {
  // Function to update spinner state based on status
  function updateSpinnerState() {
    const statusBadge = document.querySelector(".status-badge");
    if (!statusBadge) return;

    const status = statusBadge.textContent.trim().toLowerCase();
    const spinner = document.querySelector(".fa-spinner");

    if (spinner) {
      if (status === "in progress") {
        spinner.classList.add("fa-spin");
      } else {
        spinner.classList.remove("fa-spin");
      }
    }
  }

  // Initial update
  updateSpinnerState();

  // Set up a mutation observer to detect changes in the status badge
  const statusBadge = document.querySelector(".status-badge");
  if (statusBadge) {
    const observer = new MutationObserver(updateSpinnerState);
    observer.observe(statusBadge, {
      childList: true,
      characterData: true,
      subtree: true,
    });
  }
});

document.addEventListener("DOMContentLoaded", function () {
  const searchInput = document.querySelector('input[name="search"]');
  const form = searchInput.closest("form");

  if (searchInput && form) {
    let typingTimer;
    const delay = 500; // milliseconds

    searchInput.addEventListener("input", function () {
      clearTimeout(typingTimer);
      typingTimer = setTimeout(() => {
        form.submit(); // 🔥 Auto-submit the form
      }, delay);
    });
  }
});
