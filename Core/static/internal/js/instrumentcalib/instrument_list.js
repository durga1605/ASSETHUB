const CAN_WRITE =
  document.getElementById("can-write")?.dataset.value === "true";

document.addEventListener("DOMContentLoaded", function () {
  const instruments = JSON.parse(
    document.getElementById("instrument-data").textContent,
  );

  const table = new Tabulator("#instrumentTable", {
    data: instruments,
    layout: "fitData",

    responsiveLayout: false,

    movableColumns: true,

    resizableColumns: true,

    pagination: "local",

    paginationSize: 10,

    maxHeight: "500px",

    columnMinWidth: 140,

    columns: [
      { title: "Instrument ID", field: "instrument_id" },
      { title: "Instrument Name", field: "name" },
      {
        title: "Instrument Description",
        field: "instrument_description",
        formatter: (cell) => cell.getValue() || "-",
      },

      {
        title: "Last Calibration",
        field: "last_calibration_date",
        formatter: (c) =>
          c.getValue() ? new Date(c.getValue()).toLocaleDateString() : "-",
      },

      {
        title: "Frequency",
        formatter: (cell) => {
          let r = cell.getRow().getData();
          return `${r.calibration_frequency} ${r.calibration_unit}`;
        },
      },

      {
        title: "Next Calibration",
        field: "planned_calibration_date",
        formatter: (c) =>
          c.getValue() ? new Date(c.getValue()).toLocaleDateString() : "-",
      },

      {
        title: "Procedure",
        formatter: (cell) => {
          let r = cell.getRow().getData();
          return r.procedure_file
            ? `<a href="${r.procedure_file}" target="_blank" class="btn btn-sm btn-outline-primary">View</a>`
            : "-";
        },
      },
      {
        title: "Calibration SOP",
        field: "calibration_sop_files",
        formatter: (cell) => {
          const files = cell.getValue() || [];
          if (!files.length) return "-";
          return files
            .map(
              (file) =>
                `<a href="${file.url}" target="_blank" class="btn btn-sm btn-outline-primary me-1 mb-1">${file.name}</a>`,
            )
            .join("");
        },
      },
      {
        title: "Child Gauges",
        field: "part_gauges",
        formatter: (cell) => {
          const files = cell.getValue() || [];
          if (!files.length) return "-";
          return files
            .map(
              (file) =>
                `<a href="${file.url}" target="_blank" class="btn btn-sm btn-outline-secondary me-1 mb-1">${file.name}</a>`,
            )
            .join("");
        },
      },
      {
        title: "Location",
        field: "location",
        formatter: (cell) => cell.getValue() || "-",
      },

      {
        title: "Status",
        field: "status",
        formatter: (cell) => {
          let v = cell.getValue();
          if (v === "OVERDUE")
            return `<span class="badge bg-danger">Overdue</span>`;
          if (v === "DUE SOON")
            return `<span class="badge bg-warning text-dark">Due Soon</span>`;
          if (v === "SCHEDULED")
            return `<span class="badge bg-success">Scheduled</span>`;
          return `<span class="badge bg-secondary">No Plan</span>`;
        },
      },
      { title: "Manufacturer", field: "manufacturer" },
      { title: "Calibration supplier", field: "calibration_supplier" },
      { title: "Service rovider", field: "service_provider" },

      {
        title: "Actions",
        width: 280, // 👈 force enough space for 3 buttons
        hozAlign: "center",
        formatter: (cell) => {
          let r = cell.getRow().getData();
          ``;
          // Always allow History
          let historyBtn = `
          <a href="/core/instrument/${r.id}/history/"
            class="btn btn-sm btn-dark">History</a>
        `;

          // Role 1 → only history
          if (!CAN_WRITE) {
            return historyBtn;
          }

          // Other roles → all buttons
          return `
          <a href="/core/instrument/${r.id}/edit/"
            class="btn btn-sm btn-warning">Edit</a>
          <a href="/core/instrument/${r.id}/calibrate/"
            class="btn btn-sm btn-info">Calibrate</a>
           ${
             r.can_delete
               ? `<button class="btn btn-sm btn-danger deleteInstrument"
                   data-id="${r.id}">
               Delete
           </button>`
               : ""
           }

          ${historyBtn}
        `;
        },
      },
    ],
  });
  $(document).on("click", ".deleteInstrument", function () {
    const id = $(this).data("id");

    Swal.fire({
      title: "Are you sure?",
      text: "This instrument will be deleted permanently.",
      icon: "warning",
      showCancelButton: true,
      confirmButtonColor: "#d33",
      cancelButtonColor: "#6c757d",
      confirmButtonText: "Yes, Delete",
      cancelButtonText: "Cancel",
    }).then((result) => {
      if (result.isConfirmed) {
        window.location.href = `/core/delete_instrument/${id}/`;
      }
    });
  });
  // Shift + Mouse Wheel = Horizontal Scroll
  const tableHolder = document.querySelector(
    "#instrumentTable .tabulator-tableholder",
  );

  if (tableHolder) {
    tableHolder.addEventListener(
      "wheel",
      function (e) {
        if (e.shiftKey) {
          e.preventDefault();
          this.scrollLeft += e.deltaY;
        }
      },
      { passive: false },
    );
  }
  populateLocationFilter();

  // ✅ Record count
  function updateCount() {
    document.getElementById("recordCount").innerText =
      "Total Records : " + table.getDataCount("active");
  }

  // Always update count after table renders
  table.on("renderComplete", function () {
    updateCount();
  });

  // URL param status
  const params = new URLSearchParams(window.location.search);
  const urlStatus = params.get("status");

  if (urlStatus) {
    document.getElementById("status_filter").value = urlStatus;
    table.setFilter("status", "=", urlStatus);
  }
  function populateLocationFilter() {
    const locations = new Set();

    instruments.forEach((row) => {
      if (row.location) locations.add(row.location);
    });

    const select = document.getElementById("location_filter");

    // clear existing except "All"
    select.innerHTML = '<option value="">All</option>';

    Array.from(locations)
      .sort()
      .forEach((loc) => {
        const opt = document.createElement("option");
        opt.value = loc;
        opt.textContent = loc;
        select.appendChild(opt);
      });
  }

  // APPLY FILTER
  document.getElementById("applyFilter").addEventListener("click", function () {
    let start = document.getElementById("start_date").value;
    let end = document.getElementById("end_date").value;
    let status = document.getElementById("status_filter").value;
    let location = document.getElementById("location_filter").value;
    let filters = [];

    if (status) filters.push({ field: "status", type: "=", value: status });
    if (location)
      filters.push({ field: "location", type: "=", value: location });
    if (start)
      filters.push({
        field: "planned_calibration_date",
        type: ">=",
        value: start,
      });
    if (end)
      filters.push({
        field: "planned_calibration_date",
        type: "<=",
        value: end,
      });

    table.setFilter(filters);
  });

  // CLEAR FILTER
  document.getElementById("clearFilter").addEventListener("click", function () {
    table.clearFilter();
    document.getElementById("start_date").value = "";
    document.getElementById("end_date").value = "";
    document.getElementById("status_filter").value = "";
    document.getElementById("location_filter").value = "";
    updateCount();
  });
  document
    .getElementById("download-xlsx")
    .addEventListener("click", function () {
      table.download("xlsx", "Instrument_List.xlsx", {
        sheetName: "Instruments",
      });
    });

  document
    .getElementById("download-pdf")
    .addEventListener("click", function () {
      table.download("pdf", "Instrument_List.pdf", {
        orientation: "landscape",
        title: "Instrument Calibration Report",

        autoTable: {
          headStyles: { fillColor: [60, 130, 246], textColor: 255 },
          showHead: "everyPage", // 👈 THIS is the key line
        },
      });
    });
  // ============================
  // Global Search (ALL columns)
  // ============================

  document
    .getElementById("globalSearch")
    .addEventListener("input", function () {
      const value = this.value.toLowerCase();

      if (!value) {
        table.clearFilter();
        updateCount();
        return;
      }

      table.setFilter(function (row) {
        return Object.values(row).some((v) =>
          String(v).toLowerCase().includes(value),
        );
      });

      updateCount();
    });
});
