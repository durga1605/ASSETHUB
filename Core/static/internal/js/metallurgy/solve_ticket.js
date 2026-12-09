document.addEventListener("DOMContentLoaded", function () {
  const qrInput = document.getElementById("qr-input");
  const form = document.getElementById("solve-ticket-form");
  if (form && form.dataset.solveTicketInitialized === "true") return;
  if (form) {
    form.dataset.solveTicketInitialized = "true";
  }

  let scanTimeout = null;

  const picker = document.getElementById("reference-picker");
  const toggle = document.getElementById("reference-picker-toggle");
  const menu = document.getElementById("reference-picker-menu");
  const search = document.getElementById("reference-picker-search");
  const selectedValue = document.getElementById("reference_no");
  const selectedLabel = document.getElementById("selected-reference-label");
  const errorMessage = document.getElementById("reference-picker-error");
  const noTickets = document.getElementById("reference-picker-no-tickets");
  const noResults = document.getElementById("reference-picker-no-results");

  if (qrInput) {
    window.setInterval(() => {
      if (
        typeof Swal !== "undefined" &&
        typeof Swal.isVisible === "function" &&
        Swal.isVisible()
      ) {
        return;
      }

      if (menu && !menu.hidden) return;

      const activeElement = document.activeElement;
      const hasUserFocus =
        activeElement &&
        activeElement !== document.body &&
        activeElement !== qrInput &&
        activeElement.matches(
          "input, select, textarea, button, a, [contenteditable='true'], [tabindex]:not([tabindex='-1'])"
        );
      if (!hasUserFocus && activeElement !== qrInput) {
        qrInput.focus({ preventScroll: true });
      }
    }, 500);
  }

  function setPickerOpen(isOpen) {
    if (!toggle || !menu) return;
    toggle.setAttribute("aria-expanded", String(isOpen));
    menu.hidden = !isOpen;
    if (isOpen && search) {
      search.focus();
    }
  }

  function filterTickets() {
    if (!search) return;
    const query = search.value.trim().toLocaleLowerCase();
    const rows = picker
      ? Array.from(picker.querySelectorAll("[data-ticket-row]"))
      : [];
    let visibleRows = 0;
    let remainingRows = 0;

    rows.forEach((row) => {
      remainingRows += 1;
      const matches = (row.dataset.search || "").toLocaleLowerCase().includes(query);
      row.hidden = !matches;
      if (matches) visibleRows += 1;
    });

    if (noTickets) {
      noTickets.hidden = remainingRows > 0;
    }
    if (noResults) {
      noResults.hidden = remainingRows === 0 || visibleRows > 0;
    }
  }

  function showToast(icon, title, text) {
    if (typeof Swal !== "undefined") {
      Swal.fire({
        icon,
        title,
        text,
        timer: 2600,
        showConfirmButton: false,
        toast: true,
        position: "top-end",
      });
      return;
    }

    window.alert(text || title);
  }

  const flashContainer = document.getElementById("metallurgy-flash-messages");
  if (flashContainer) {
    flashContainer.querySelectorAll(".message-item").forEach((messageEl) => {
      const tags = (messageEl.dataset.icon || "success").toLowerCase();
      const icon = tags.includes("error")
        ? "error"
        : tags.includes("warning")
          ? "warning"
          : "success";
      showToast(icon, messageEl.dataset.title || "Done");
    });
  }

  async function deleteTicket(button) {
    if (button.dataset.deleting === "true") return;
    if (typeof Swal === "undefined") {
      showToast("error", "Unable to delete", "The confirmation dialog is unavailable.");
      return;
    }

    const confirmation = await Swal.fire({
      title: "Are you sure?",
      text: "Do you want to delete this Metallurgy Ticket?",
      icon: "warning",
      showCancelButton: true,
      confirmButtonText: "Yes, Delete",
      cancelButtonText: "No, Cancel",
      reverseButtons: true,
    });

    if (!confirmation.isConfirmed) return;

    const row = button.closest("[data-ticket-row]");
    const csrfInput = form && form.querySelector('input[name="csrfmiddlewaretoken"]');
    const csrfCookie = document.cookie
      .split("; ")
      .find((cookie) => cookie.startsWith("csrftoken="));
    const csrfToken =
      (csrfInput && csrfInput.value) ||
      (csrfCookie ? decodeURIComponent(csrfCookie.slice("csrftoken=".length)) : "");
    if (!csrfToken) {
      showToast(
        "error",
        "Delete failed",
        "The security token is missing. Refresh the page and try again."
      );
      return;
    }

    button.disabled = true;
    button.dataset.deleting = "true";

    const deleteUrl = button.dataset.deleteUrl;

    try {
      const response = await fetch(deleteUrl, {
        method: "POST",
        credentials: "same-origin",
        headers: {
          Accept: "application/json",
          "X-Requested-With": "XMLHttpRequest",
          "X-CSRFToken": csrfToken,
        },
      });
      const contentType = response.headers.get("content-type") || "";
      if (!contentType.includes("application/json")) {
        throw new Error("The server returned an unexpected response. Refresh and try again.");
      }
      const result = await response.json();

      if (!response.ok || !result.success) {
        throw new Error(
          result.message || `The request failed (${response.status}).`
        );
      }

      const deletedValue = row ? row.dataset.ticketValue : "";
      if (row) row.remove();
      if (selectedValue && selectedValue.value === deletedValue) {
        selectedValue.value = "";
        if (selectedLabel) {
          selectedLabel.textContent = "Select Reference";
        }
      }
      filterTickets();

      showToast(
        result.warning ? "warning" : "success",
        result.warning ? "Deleted with a warning" : "Ticket deleted",
        result.warning || result.message || "The ticket was deleted."
      );
    } catch (error) {
      button.disabled = false;
      delete button.dataset.deleting;
      showToast(
        "error",
        "Delete failed",
        error.message || "The ticket could not be deleted."
      );
    }
  }

  if (toggle && menu) {
    toggle.addEventListener("click", () => {
      setPickerOpen(menu.hidden);
    });

    document.addEventListener("click", (event) => {
      if (
        event.target &&
        typeof event.target.closest === "function" &&
        event.target.closest(".swal2-container")
      ) {
        return;
      }
      if (picker && !picker.contains(event.target)) {
        setPickerOpen(false);
      }
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && !menu.hidden) {
        if (
          typeof Swal !== "undefined" &&
          typeof Swal.isVisible === "function" &&
          Swal.isVisible()
        ) {
          return;
        }
        setPickerOpen(false);
        toggle.focus();
      }
    });
  }

  if (search) {
    search.addEventListener("input", filterTickets);
    search.addEventListener("keydown", (event) => {
      if (event.key === "Enter") {
        event.preventDefault();
      }
    });
  }

  if (picker) {
    picker.addEventListener("click", (event) => {
      const target = event.target instanceof Element ? event.target : null;
      if (!target) return;

      const deleteButton = target.closest("[data-ticket-delete]");
      if (deleteButton) {
        event.preventDefault();
        event.stopPropagation();
        deleteTicket(deleteButton);
        return;
      }

      const selectButton = target.closest("[data-ticket-select]");
      if (selectButton) {
        selectedValue.value = selectButton.dataset.value;
        selectedLabel.textContent = selectButton.dataset.label;
        if (errorMessage) {
          errorMessage.classList.remove("is-visible");
        }
        setPickerOpen(false);
        toggle.focus();
      }
    });
  }

  if (form) {
    form.addEventListener("submit", (event) => {
      if (selectedValue && !selectedValue.value) {
        event.preventDefault();
        if (errorMessage) {
          errorMessage.classList.add("is-visible");
        }
        setPickerOpen(true);
      }
    });
  }

  if (qrInput) {
    qrInput.addEventListener("input", function () {
      clearTimeout(scanTimeout);
      scanTimeout = setTimeout(() => {
        const value = qrInput.value.trim();
        if (!value) return;

        const solvePathSuffix = "/solve-ticket/";
        const solvePathIndex = window.location.pathname.lastIndexOf(solvePathSuffix);
        if (solvePathIndex < 0) {
          showToast("error", "Invalid QR code", "The ticket URL could not be determined.");
          qrInput.value = "";
          return;
        }

        const fillPath = `${window.location.pathname.slice(
          0,
          solvePathIndex
        )}/metallurgy/fill/`;
        let finalUrl;
        if (
          value.startsWith("http://") ||
          value.startsWith("https://") ||
          value.startsWith("/")
        ) {
          let scannedUrl;
          try {
            scannedUrl = new URL(value, window.location.origin);
          } catch {
            showToast("error", "Invalid QR code", "The ticket URL is invalid.");
            qrInput.value = "";
            return;
          }
          if (
            scannedUrl.origin !== window.location.origin ||
            !scannedUrl.pathname.startsWith(fillPath)
          ) {
            showToast(
              "error",
              "Invalid QR code",
              "Only Metallurgy ticket QR codes from this site are supported."
            );
            qrInput.value = "";
            return;
          }
          finalUrl = scannedUrl.href;
        } else {
          finalUrl = `${window.location.origin}${fillPath}${encodeURIComponent(
            value
          )}/`;
        }

        window.location.href = finalUrl;
        qrInput.value = "";
      }, 200);
    });
  }
});
