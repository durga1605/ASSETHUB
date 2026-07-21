document.addEventListener("DOMContentLoaded", function () {
  const stocks = JSON.parse(document.getElementById("stock-data").textContent);

  function updateCount() {
    const count = table.getDataCount("active");
    $("#recordCount").text(`Total Records : ${count}`);
  }

  const table = new Tabulator("#stockTable", {
    data: stocks,
    layout: "fitData",
    responsiveLayout: false,
    movableColumns: true,
    resizableColumns: true,
    pagination: "local",
    paginationSize: 25,
    maxHeight: "500px",
    columnMinWidth: 140,
    columns: [
      {
        title: "Date",
        field: "date",
        formatter: (c) =>
          c.getValue()
            ? new Date(c.getValue()).toLocaleDateString("en-GB")
            : "-",
      },
      {
        title: "Tray Type",
        field: "tray_type_name",
        formatter: (c) => c.getValue() || "-",
      },
      { title: "Opening Qty", field: "opening_qty", hozAlign: "center" },
      { title: "Issued Qty", field: "issued_qty", hozAlign: "center" },
      { title: "Received Qty", field: "received_qty", hozAlign: "center" },
      { title: "Closing Qty", field: "closing_qty", hozAlign: "center" },
      {
        title: "Issued Location",
        field: "location_name",
        formatter: (c) => c.getValue() || "-",
      },
    ],
  });

  table.on("renderComplete", updateCount);
  updateCount();

  $("#applyFilter").on("click", function () {
    const startDate = $("#start_date").val();
    const endDate = $("#end_date").val();
    const trayType = $("#tray_type_filter").val();
    const location = $("#location_filter").val();

    table.setFilter(function (data) {
      let match = true;

      if (startDate) {
        if (!data.date || data.date < startDate) match = false;
      }
      if (endDate) {
        if (!data.date || data.date > endDate) match = false;
      }
      if (trayType && data.tray_type_name !== trayType) match = false;
      if (location && data.location_name !== location) match = false;

      return match;
    });
    updateCount();
  });

  $("#clearFilter").on("click", function () {
    $("#start_date, #end_date, #tray_type_filter, #location_filter").val("");
    table.clearFilter();
    updateCount();
  });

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

  document
    .getElementById("download-xlsx")
    .addEventListener("click", function () {
      table.download("xlsx", "Stock_Wise_Tray_List.xlsx", {
        sheetName: "StockWiseTray",
      });
      updateCount();
    });

  document
    .getElementById("download-pdf")
    .addEventListener("click", function () {
      table.download("pdf", "Stock_Wise_Tray_List.pdf", {
        orientation: "landscape",
        title: "Stock Wise Tray Report",
        autoTable: {
          headStyles: { fillColor: [60, 130, 246], textColor: 255 },
          showHead: "everyPage",
        },
      });
    });
});
