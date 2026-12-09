document.addEventListener("DOMContentLoaded", function () {
  console.log("metallurgy_dashboard.js loaded");

  const filterToggleBtn = document.getElementById("filterToggleBtn");
  const filterSection = document.getElementById("filterSection");
  if (filterToggleBtn && filterSection) {
    filterToggleBtn.addEventListener("click", function () {
      filterSection.hidden = !filterSection.hidden;
    });
  }

  // --- Counting animation for KPI cards ---
  if (window.jQuery) {
    jQuery(".counting").each(function () {
      const $this = jQuery(this);
      const countTo = parseInt($this.attr("data-count")) || 0;
      jQuery({ countNum: 0 }).animate(
        { countNum: countTo },
        {
          duration: 1500,
          easing: "linear",
          step: function () {
            $this.text(Math.floor(this.countNum));
          },
          complete: function () {
            $this.text(this.countNum);
          },
        },
      );
    });
  }

  // --- Tabulator initialization ---
  const reports = JSON.parse(
    document.getElementById("reports-data").textContent,
  );

  const savedDashboardPage = parseInt(
    localStorage.getItem("metallurgy-dashboard-page"),
    10,
  );

  const table = new Tabulator("#ticketTable", {
    data: reports,
    layout: "fitData",
    responsiveLayout: false,
    movableColumns: true,
    resizableColumns: true,
    pagination: "local",
    paginationSize: 10,
    paginationInitialPage: savedDashboardPage > 1 ? savedDashboardPage : 1,
    maxHeight: "500px",
    columnMinWidth: 140,
    columns: [
      { title: "Date", field: "inspected_date" },
      { title: "Report No", field: "report_register_no" },
      { title: "Created By", field: "ticket_created_by" },
      { title: "Part Number", field: "part_number" },
      { title: "Part Name", field: "part_name" },
      { title: "IOM Ref", field: "reference_no" },
      { title: "Batch No", field: "batch_number" },
      { title: "Process", field: "process" },
      { title: "Checked By", field: "checked_by" },
      { title: "Verified By", field: "verified_by" },
      { title: "Approved By", field: "approved_by" },
      {
        title: "Status",
        field: "status",
        formatter: (cell) => {
          const v = cell.getValue();
          if (v === "created")
            return `<span class="badge text-bg-primary">Created</span>`;
          if (v === "received")
            return `<span class="badge text-bg-warning text-dark">Received</span>`;
          if (v === "solved")
            return `<span class="badge text-bg-success">Solved</span>`;
          if (v === "SUBMITTED")
            return `<span class="badge text-bg-primary">Submitted</span>`;
          if (v === "RESUBMITTED")
            return `<span class="badge text-bg-info">Resubmitted</span>`;
          if (v === "REJECTED" || v === "CORRECTION_PENDING")
            return `<span class="badge text-bg-danger">${v}</span>`;
          if (v === "VERIFIED")
            return `<span class="badge text-bg-info">Verified</span>`;
          if (v === "APPROVED")
            return `<span class="badge text-bg-success">Approved</span>`;
          return `<span class="badge bg-dark">Unknown</span>`;
        },
      },
      { title: "Rejection Reason", field: "rejection_reason" },
      {
        title: "Report",
        formatter: (cell) => {
          let reportUrl = cell.getRow().getData().report_url;
          if (reportUrl && !reportUrl.startsWith("/core")) {
            reportUrl = "/core" + reportUrl;
          }
          return reportUrl
            ? `<a href="${reportUrl}" class="btn btn-sm btn-dark">Report</a>`
            : `<span class="text-muted">Pending</span>`;
        },
      },
    ],
  });

  table.on("tableBuilt", function () {
    updateCount();
    setupHorizontalScroll("ticketTable");
  });
  table.on("dataLoaded", updateCount);
  table.on("renderComplete", updateCount);
  table.on("pageLoaded", function (page) {
    localStorage.setItem("metallurgy-dashboard-page", page);
  });

  // Mouse wheel horizontal scroll on the table holder element
  function setupHorizontalScroll(tableId) {
    const tableHolder = document.querySelector(
      `#${tableId} .tabulator-tableholder`,
    );

    if (tableHolder && !tableHolder.dataset.scrollSetup) {
      tableHolder.dataset.scrollSetup = "true";
      tableHolder.addEventListener(
        "wheel",
        function (e) {
          if (e.deltaY === 0) return;
          if (tableHolder.scrollWidth > tableHolder.clientWidth) {
            e.preventDefault();
            tableHolder.scrollLeft += e.deltaY;
          }
        },
        { passive: false },
      );
    }
  }

  function updateCount() {
    document.getElementById("recordCount").innerText =
      "Total Records : " + table.getDataCount("active");
  }

  // Ensure count updates after full render
  setTimeout(function () {
    updateCount();
  }, 500);

  // APPLY FILTER
  const applyFilterBtn = document.getElementById("applyFilter");
  if (applyFilterBtn) {
    applyFilterBtn.addEventListener("click", function () {
      let start = document.getElementById("start_date").value;
      let end = document.getElementById("end_date").value;
      let status = document.getElementById("status_filter").value;
      let filters = [];

      if (status) filters.push({ field: "status", type: "=", value: status });
      if (start)
        filters.push({
          field: "inspected_date",
          type: ">=",
          value: start,
        });
      if (end)
        filters.push({
          field: "inspected_date",
          type: "<=",
          value: end,
        });

      table.setFilter(filters);
      updateCount();
    });
  }

  // CLEAR FILTER
  const clearFilterBtn = document.getElementById("clearFilter");
  if (clearFilterBtn) {
    clearFilterBtn.addEventListener("click", function () {
      table.clearFilter();
      const startEl = document.getElementById("start_date");
      const endEl = document.getElementById("end_date");
      const statusEl = document.getElementById("status_filter");
      if (startEl) startEl.value = "";
      if (endEl) endEl.value = "";
      if (statusEl) statusEl.value = "";
      updateCount();
    });
  }

  document
    .getElementById("download-xlsx")
    .addEventListener("click", function () {
      table.download("xlsx", "Metallurgy_Tickets.xlsx", {
        sheetName: "Tickets",
      });
    });

  document
    .getElementById("download-pdf")
    .addEventListener("click", function () {
      table.download("pdf", "Metallurgy_Tickets.pdf", {
        orientation: "landscape",
        title: "Metallurgy Ticket Report",
        autoTable: {
          headStyles: { fillColor: [60, 130, 246], textColor: 255 },
          showHead: "everyPage",
        },
      });
    });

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

  // --- Highcharts initialization ---
  function initCharts() {
    if (!window.Highcharts) {
      console.warn("Highcharts not loaded");
      return;
    }

    const createdCount =
      parseInt(document.getElementById("created_count")?.value) || 0;
    const receivedCount =
      parseInt(document.getElementById("received_count")?.value) || 0;
    const solvedTickets =
      parseInt(document.getElementById("solved_tickets")?.value) || 0;

    let dates = [],
      reportCounts = [];
    try {
      const datesEl = document.getElementById("dates");
      const countsEl = document.getElementById("report_counts");
      if (datesEl) dates = JSON.parse(datesEl.value || "[]");
      if (countsEl) reportCounts = JSON.parse(countsEl.value || "[]");
    } catch (e) {
      console.error("Failed to parse chart data:", e);
    }

    if (document.getElementById("statusChart")) {
      Highcharts.chart("statusChart", {
        chart: { type: "pie" },
        title: { text: "Tickets by Status" },
        colors: ["#38182F", "#2F394D", "#56666B"],
        credits: { enabled: false },
        accessibility: { enabled: false },
        series: [
          {
            name: "Tickets",
            colorByPoint: true,
            data: [
              { name: "Created", y: createdCount },
              { name: "Received", y: receivedCount },
              { name: "Solved", y: solvedTickets },
            ],
          },
        ],
      });
    }

    if (document.getElementById("trendChart")) {
      Highcharts.chart("trendChart", {
        chart: { type: "line" },
        title: { text: "Tickets Over Time" },
        xAxis: { categories: dates },
        yAxis: { title: { text: "Number of Tickets" } },
        series: [
          {
            name: "Tickets",
            data: reportCounts,
            color: "#330036",
            marker: {
              fillColor: "#EEE1B3",
              lineWidth: 2,
              lineColor: "#330036",
            },
          },
        ],
        credits: { enabled: false },
        accessibility: { enabled: false },
      });
    }

    if (document.getElementById("inspectedByTrendChart")) {
      let inspectedByDates = [];
      let inspectedBySeries = [];
      try {
        const datesEl = document.getElementById("inspected_by_dates");
        const seriesEl = document.getElementById("inspected_by_series");
        if (datesEl) inspectedByDates = JSON.parse(datesEl.value || "[]");
        if (seriesEl) inspectedBySeries = JSON.parse(seriesEl.value || "[]");
      } catch (e) {
        console.error("Failed to parse inspected-by chart data:", e);
      }

      Highcharts.chart("inspectedByTrendChart", {
        chart: { type: "line" },
        title: { text: "Inspected Reports by Checker" },
        xAxis: { categories: inspectedByDates, title: { text: "Date" } },
        yAxis: { title: { text: "Reports Checked" }, min: 0 },
        series: inspectedBySeries,
        credits: { enabled: false },
        accessibility: { enabled: false },
        plotOptions: {
          series: {
            marker: { enabled: false },
          },
        },
      });
    }

    if (document.getElementById("partTrendSurfaceChart")) {
      let partNumbers = [];
      let partTrendData = {};
      try {
        partNumbers = JSON.parse(
          document.getElementById("part_numbers").value || "[]",
        );
        partTrendData = JSON.parse(
          document.getElementById("part_trend_data").value || "{}",
        );
      } catch (e) {
        console.error("Failed to parse part trend data:", e);
      }

      function exportPartTrendToExcel(selectedPart, data) {
        if (!window.XLSX) {
          console.error("SheetJS is not available for the trend export.");
          window.alert("Excel export is unavailable. Please reload the page.");
          return;
        }

        const batchNumbers = data.batch_numbers || [];
        const surfaceRows = [["Batch No", "Surface Hardness"]];
        const coreRows = [["Batch No", "Core Hardness"]];
        const ecdRows = [["Batch No", "ECD"]];
        batchNumbers.forEach((batchNumber, index) => {
          surfaceRows.push([
            batchNumber || "",
            (data.surface_hardness || [])[index] ?? "",
          ]);
          coreRows.push([
            batchNumber || "",
            (data.core_hardness || [])[index] ?? "",
          ]);
          ecdRows.push([batchNumber || "", (data.ecd || [])[index] ?? ""]);
        });

        const workbook = window.XLSX.utils.book_new();
        window.XLSX.utils.book_append_sheet(
          workbook,
          window.XLSX.utils.aoa_to_sheet(surfaceRows),
          "Surface Hardness",
        );
        window.XLSX.utils.book_append_sheet(
          workbook,
          window.XLSX.utils.aoa_to_sheet(coreRows),
          "Core Hardness",
        );
        window.XLSX.utils.book_append_sheet(
          workbook,
          window.XLSX.utils.aoa_to_sheet(ecdRows),
          "ECD",
        );

        const filenamePart = selectedPart.replace(/[^\w.-]+/g, "_");
        window.XLSX.writeFile(
          workbook,
          `Metallurgy_Trend_${filenamePart}.xlsx`,
        );
      }

      function getTrendExportingOptions(selectedPart, data) {
        const defaultMenuItems =
          Highcharts.getOptions().exporting.buttons.contextButton.menuItems;

        return {
          enabled: true,
          menuItemDefinitions: {
            downloadMetallurgyExcel: {
              text: "Download Excel (.xlsx)",
              onclick: function () {
                exportPartTrendToExcel(selectedPart, data);
              },
            },
          },
          buttons: {
            contextButton: {
              menuItems: defaultMenuItems.concat("downloadMetallurgyExcel"),
            },
          },
        };
      }

      const partSelect = document.getElementById("part_number_filter");
      if (partSelect) {
        partSelect.innerHTML =
          '<option value="">Select Part Number</option>' +
          partNumbers.map((p) => `<option value="${p}">${p}</option>`).join("");

        partSelect.addEventListener("change", function () {
          const selectedPart = this.value;
          if (!selectedPart || !partTrendData[selectedPart]) {
            if (window.partTrendSurfaceChartInstance)
              window.partTrendSurfaceChartInstance.destroy();
            if (window.partTrendCoreChartInstance)
              window.partTrendCoreChartInstance.destroy();
            if (window.partTrendEcdChartInstance)
              window.partTrendEcdChartInstance.destroy();
            return;
          }
          const data = partTrendData[selectedPart];
          if (window.partTrendSurfaceChartInstance)
            window.partTrendSurfaceChartInstance.destroy();
          if (window.partTrendCoreChartInstance)
            window.partTrendCoreChartInstance.destroy();
          if (window.partTrendEcdChartInstance)
            window.partTrendEcdChartInstance.destroy();

          const surfaceSeries = data.surface_hardness.filter(
            (v) => v !== null && v !== undefined,
          ).length
            ? [
                {
                  name: "Surface Hardness",
                  data: data.surface_hardness,
                  color: "#309c54",
                  dataLabels: {
                    enabled: true,
                    formatter: function () {
                      return data.surface_hardness_str[this.point.index] || "";
                    },
                  },
                },
              ]
            : [];
          const coreSeries = data.core_hardness.filter(
            (v) => v !== null && v !== undefined,
          ).length
            ? [
                {
                  name: "Core Hardness",
                  data: data.core_hardness,
                  color: "#2972ad",
                  dataLabels: {
                    enabled: true,
                    formatter: function () {
                      return data.core_hardness_str[this.point.index] || "";
                    },
                  },
                },
              ]
            : [];
          const ecdSeries = data.ecd.filter(
            (v) => v !== null && v !== undefined,
          ).length
            ? [
                {
                  name: "ECD",
                  data: data.ecd,
                  color: "#cc2687",
                  dataLabels: { enabled: true, format: "{y}" },
                },
              ]
            : [];

          window.partTrendSurfaceChartInstance = Highcharts.chart(
            "partTrendSurfaceChart",
            {
              chart: { type: "line" },
              title: { text: `Surface Hardness Trend - ${selectedPart}` },
              xAxis: { categories: data.batch_numbers || [] },
              yAxis: { title: { text: "Surface Hardness" } },
              series: surfaceSeries,
              credits: { enabled: false },
              accessibility: { enabled: false },
              exporting: getTrendExportingOptions(selectedPart, data),
            },
          );

          window.partTrendCoreChartInstance = Highcharts.chart(
            "partTrendCoreChart",
            {
              chart: { type: "line" },
              title: { text: `Core Hardness Trend - ${selectedPart}` },
              xAxis: { categories: data.batch_numbers || [] },
              yAxis: { title: { text: "Core Hardness" } },
              series: coreSeries,
              credits: { enabled: false },
              accessibility: { enabled: false },
              exporting: getTrendExportingOptions(selectedPart, data),
            },
          );

          window.partTrendEcdChartInstance = Highcharts.chart(
            "partTrendEcdChart",
            {
              chart: { type: "line" },
              title: { text: `ECD Trend - ${selectedPart}` },
              xAxis: { categories: data.batch_numbers || [] },
              yAxis: { title: { text: "ECD" } },
              series: ecdSeries,
              credits: { enabled: false },
              accessibility: { enabled: false },
              exporting: getTrendExportingOptions(selectedPart, data),
            },
          );
        });
      }
    }
  }

  // Wait for Highcharts if not yet loaded
  if (window.Highcharts) {
    initCharts();
  } else {
    const interval = setInterval(() => {
      if (window.Highcharts) {
        clearInterval(interval);
        initCharts();
      }
    }, 100);
  }
});
