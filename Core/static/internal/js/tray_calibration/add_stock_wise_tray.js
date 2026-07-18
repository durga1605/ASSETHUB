document.addEventListener("DOMContentLoaded", function () {
  const form = document.getElementById("stockWiseForm");
  const today = new Date().toISOString().split("T")[0];
  const dateInput = document.getElementById("date");
  const trayTypeSelect = document.getElementById("tray_type");
  const locationSelect = document.getElementById("issued_location");
  const openingInput = document.getElementById("opening_qty");
  const issuedInput = document.getElementById("issued_qty");
  const receivedInput = document.getElementById("received_qty");
  const closingInput = document.getElementById("closing_qty");
  const openingHint = document.getElementById("openingHint");
  const openingQtyUrl = form?.dataset?.openingQtyUrl || "";

  if (dateInput) {
    dateInput.value = today;
  }

  function parseQty(value) {
    if (value === "" || value === null || value === undefined) {
      return null;
    }
    const num = parseInt(value, 10);
    return Number.isNaN(num) ? null : Math.max(0, num);
  }

  function recalculateClosing() {
    if (!openingInput || !issuedInput || !receivedInput || !closingInput) {
      return null;
    }

    const opening = parseQty(openingInput.value);
    const issued = parseQty(issuedInput.value);
    const received = parseQty(receivedInput.value);

    if (opening === null && issued === null && received === null) {
      closingInput.value = "";
      closingInput.classList.remove("text-danger");
      return null;
    }

    const closing = (opening ?? 0) + (received ?? 0) - (issued ?? 0);

    closingInput.value = closing;
    closingInput.classList.toggle("text-danger", closing < 0);
    return closing;
  }

  function updateOpeningHint(data) {
    if (!openingHint) return;

    if (data.previous_date) {
      openingHint.textContent =
        `Suggested from closing on ${data.previous_date}` +
        (data.previous_closing_qty !== null &&
        data.previous_closing_qty !== undefined
          ? ` (${data.previous_closing_qty}) — edit if needed`
          : "");
      return;
    }

    openingHint.textContent = "No previous record — enter opening qty manually";
  }

  function setOpeningLoading(isLoading) {
    if (!openingHint) return;
    if (isLoading) {
      openingHint.textContent = "Loading suggested opening quantity...";
    }
  }

  function fetchOpeningQty() {
    if (!dateInput || !trayTypeSelect || !locationSelect || !openingInput) {
      return;
    }

    const date = dateInput.value;
    const trayType = trayTypeSelect.value;
    const location = locationSelect.value;

    if (!date || !trayType || !location) {
      openingInput.value = "";
      if (openingHint) openingHint.textContent = "";
      recalculateClosing();
      return;
    }

    if (!openingQtyUrl) {
      openingHint.textContent = "Opening qty API URL missing.";
      return;
    }

    const params = new URLSearchParams({
      date,
      tray_type: trayType,
      issued_location: location,
    });
    const requestUrl = `${openingQtyUrl}?${params.toString()}`;

    setOpeningLoading(true);

    fetch(requestUrl, {
      method: "GET",
      credentials: "same-origin",
      headers: { "X-Requested-With": "XMLHttpRequest" },
    })
      .then(async (res) => {
        const data = await res.json();
        if (!res.ok) {
          throw new Error(data.detail || "Unable to load opening quantity.");
        }
        return data;
      })
      .then((data) => {
        if (data.previous_date) {
          openingInput.value = parseQty(String(data.opening_qty)) ?? "";
        } else {
          openingInput.value = "";
        }
        updateOpeningHint(data);
        recalculateClosing();
      })
      .catch((error) => {
        openingInput.value = "";
        if (openingHint) {
          openingHint.textContent =
            error?.message || "Unable to load opening quantity.";
        }
        recalculateClosing();
      });
  }

  [dateInput, trayTypeSelect, locationSelect].forEach((el) => {
    if (!el) return;
    el.addEventListener("change", fetchOpeningQty);
  });

  if (openingInput) {
    openingInput.addEventListener("input", function () {
      if (this.value !== "" && this.value < 0) this.value = 0;
      recalculateClosing();
    });
  }

  [issuedInput, receivedInput].forEach((el) => {
    if (!el) return;
    el.addEventListener("input", function () {
      if (this.value !== "" && this.value < 0) this.value = 0;
      recalculateClosing();
    });
  });

  fetchOpeningQty();

  if (form) {
    form.addEventListener("submit", function (e) {
      e.preventDefault();

      const opening = parseQty(openingInput?.value);
      if (opening === null) {
        Swal.fire({
          icon: "error",
          title: "Opening Qty Required",
          text: "Please enter opening quantity.",
        });
        openingInput?.focus();
        return;
      }

      const closing = recalculateClosing();
      if (closing < 0) {
        Swal.fire({
          icon: "error",
          title: "Invalid Quantities",
          text: "Closing quantity cannot be negative. Reduce issued qty or increase received qty.",
        });
        return;
      }

      Swal.fire({
        title: "Are you sure?",
        text: "Do you want to add this Stock Wise Tray record?",
        icon: "question",
        showCancelButton: true,
        confirmButtonText: "Yes, Submit",
        cancelButtonText: "Cancel",
      }).then((result) => {
        if (result.isConfirmed) {
          form.submit();
        }
      });
    });
  }
});
