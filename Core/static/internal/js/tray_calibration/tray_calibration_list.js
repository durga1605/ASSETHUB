document.addEventListener("DOMContentLoaded", function () {
  const trays = JSON.parse(document.getElementById("tray-data").textContent);

  const table = new Tabulator("#trayTable", {
    data: trays,
    layout: "fitData",
    responsiveLayout: false,
    movableColumns: true,
    resizableColumns: true,
    pagination: "local",
    paginationSize: 25,
    maxHeight: "500px",
    columnMinWidth: 140,
    tableBuilt: function () {
      setTimeout(() => updateCount(), 100);
    },
    columns: [
      { title: "Tray No", field: "tray_no" },
      {
        title: "Tray Type",
        field: "tray_type_name",
        formatter: (c) => c.getValue() || "-",
      },
      {
        title: "Tray Part No",
        field: "tray_part_no",
        formatter: (c) => c.getValue() || "-",
      },
      {
        title: "Purchase Date",
        field: "purchase_date",
        formatter: (c) =>
          c.getValue()
            ? new Date(c.getValue()).toLocaleDateString("en-GB")
            : "-",
      },
      {
        title: "Last Cleaning",
        field: "last_cleaning_date",
        formatter: (c) =>
          c.getValue()
            ? new Date(c.getValue()).toLocaleDateString("en-GB")
            : "-",
      },
      {
        title: "Frequency",
        formatter: (cell) => {
          let r = cell.getRow().getData();
          return `${r.tray_calibration_frequency} ${r.tray_calibration_unit || ""}`;
        },
      },
      {
        title: "Next Cleaning",
        field: "next_cleaning_date",
        formatter: (c) => {
          let val = c.getValue();
          if (!val) return "-";
          const today = new Date().toISOString().split("T")[0];
          const dateStr = new Date(val).toISOString().split("T")[0];
          const isOverdue = dateStr < today;
          return `<span class="badge ${isOverdue ? "bg-danger" : "bg-success"}">${new Date(val).toLocaleDateString("en-GB")}</span>`;
        },
      },
      {
        title: "Issued Location",
        field: "location_name",
        formatter: (c) => c.getValue() || "-",
      },
      {
        title: "Weight (Kg)",
        field: "tray_weight_kg",
        formatter: (c) => c.getValue() || "-",
      },
      {
        title: "Status",
        field: "status",
        formatter: (cell) => {
          const val = cell.getValue();
          if (val === "OVERDUE")
            return `<span class="badge bg-danger">${val}</span>`;
          if (val === "DUE SOON")
            return `<span class="badge bg-warning text-dark">${val}</span>`;
          if (val === "SCHEDULED")
            return `<span class="badge bg-success">${val}</span>`;
          if (val === "NO PLAN")
            return `<span class="badge bg-secondary">${val}</span>`;
          return val || "-";
        },
        hozAlign: "center",
      },
      {
        title: "Actions",
        width: 260,
        hozAlign: "center",
        formatter: (cell) => {
          const r = cell.getRow().getData();

          return `
        <a href="/core/tray-calibration/edit/${r.id}/" class="btn btn-sm btn-warning">Edit</a>
        <a href="/core/tray-calibration/calibrate/${r.id}/" class="btn btn-sm btn-black">Calibrate</a>
        <a href="/core/tray-calibration/history/${r.id}/" class="btn btn-sm btn-info">History</a>
    `;
        },
      },
    ],
  });

  // Delete confirmation (delegated to handle Tabulator rows)
  document.addEventListener("click", function (e) {
    if (e.target && e.target.classList.contains("btn-delete")) {
      const btn = e.target;
      const id = btn.dataset.id;
      const name = btn.dataset.name;
      Swal.fire({
        title: "Delete Tray?",
        text: `Are you sure you want to delete "${name}"?`,
        icon: "warning",
        showCancelButton: true,
        confirmButtonColor: "#d33",
        confirmButtonText: "Yes, Delete",
        cancelButtonText: "Cancel",
      }).then((result) => {
        if (result.isConfirmed) {
          document.getElementById("delete-form-" + id).submit();
        }
      });
    }
  });

  // Filter Logic
  $("#applyFilter").on("click", function () {
    const startDate = $("#start_date").val();
    const endDate = $("#end_date").val();
    const status = $("#status_filter").val();
    const location = $("#location_filter").val();
    const trayType = $("#tray_type_filter").val();

    table.setFilter(function (data) {
      let match = true;

      if (startDate) {
        if (!data.next_cleaning_date || data.next_cleaning_date < startDate)
          match = false;
      }
      if (endDate) {
        if (!data.next_cleaning_date || data.next_cleaning_date > endDate)
          match = false;
      }
      if (status && data.status !== status) match = false;
      if (location && data.location_name !== location) match = false;
      if (trayType && data.tray_type_name !== trayType) match = false;

      return match;
    });
    updateCount();
  });

  $("#clearFilter").on("click", function () {
    $(
      "#start_date, #end_date, #status_filter, #location_filter, #tray_type_filter",
    ).val("");
    table.clearFilter();
    updateCount();
  });

  function updateCount() {
    const count = table.getDataCount("active");
    $("#recordCount").text(`Total Records : ${count}`);
  }

  // Global Search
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

  // Download XLSX
  document
    .getElementById("download-xlsx")
    .addEventListener("click", function () {
      table.download("xlsx", "Tray_Calibration_List.xlsx", {
        sheetName: "Trays",
      });

      updateCount();
    });

  // Download PDF
  document
    .getElementById("download-pdf")
    .addEventListener("click", function () {
      table.download("pdf", "Tray_Calibration_List.pdf", {
        orientation: "landscape",
        title: "Tray Calibration Report",
        autoTable: {
          headStyles: { fillColor: [60, 130, 246], textColor: 255 },
          showHead: "everyPage",
        },
      });
    });
});
