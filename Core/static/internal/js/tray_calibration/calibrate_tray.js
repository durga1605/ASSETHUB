document.addEventListener("DOMContentLoaded", function () {
  /* ── Load server-side messages ── */
  var dataEl = document.getElementById("calibrate-tray-data");
  var dataset = dataEl ? JSON.parse(dataEl.textContent || "{}") : {};
  var msgs = Array.isArray(dataset.messages) ? dataset.messages : [];

  if (msgs.length && typeof Swal !== "undefined") {
    msgs.forEach(function (m) {
      Swal.fire(m);
    });
  }

  /* ── File size guard (7 MB) ── */
  var fileInput = document.getElementById("certificateFile");
  if (fileInput) {
    fileInput.addEventListener("change", function () {
      var MAX = 7 * 1024 * 1024;
      if (this.files.length && this.files[0].size > MAX) {
        Swal.fire({
          icon: "error",
          title: "File Too Large",
          text: "Certificate / Report must not exceed 7 MB.",
        });
        this.value = "";
      }
    });
  }

  /* ── Auto uppercase text inputs ── */
  document
    .querySelectorAll('#calibrateForm input[type="text"]')
    .forEach(function (el) {
      el.addEventListener("input", function () {
        this.value = this.value.toUpperCase();
      });
    });

  /* ── Submit confirmation ── */
  var form = document.getElementById("calibrateForm");
  if (form) {
    form.addEventListener("submit", function (e) {
      e.preventDefault();

      /* Required field check */
      var missing = [];
      form
        .querySelectorAll("input[required], select[required]")
        .forEach(function (el) {
          if (!el.value) {
            var label = el.closest(".form-group").querySelector("label");
            if (label) {
              missing.push(label.innerText.replace("*", "").trim());
            }
          }
        });

      if (missing.length) {
        Swal.fire({
          icon: "error",
          title: "Missing Fields",
          html: "Please fill: <b>" + missing.join(", ") + "</b>",
        });
        return;
      }

      Swal.fire({
        title: "Confirm Calibration?",
        text: "Submit this tray calibration record?",
        icon: "question",
        showCancelButton: true,
        confirmButtonText: "Yes, Submit",
        cancelButtonText: "Cancel",
      }).then(function (result) {
        if (result.isConfirmed) {
          form.submit();
        }
      });
    });
  }
});
