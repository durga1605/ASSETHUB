document.addEventListener("DOMContentLoaded", function () {
  console.log("metallurgy_dashboard.js loaded");

  // --- DataTables initialization ---
  if (window.$ && $.fn.DataTable) {
    // Destroy any existing instance
    if ($.fn.DataTable.isDataTable("#ticketTable")) {
      $("#ticketTable").DataTable().clear().destroy();
    }

    const table = $("#ticketTable").DataTable({
      responsive: true,
      scrollX: true,
      lengthMenu: [10, 25, 50, 100],
      language: {
        search: "_INPUT_",
        searchPlaceholder: "Search tickets...",
      },
    });
    console.log("DataTables initialized");
  } else {
    console.error("DataTables library not loaded");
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
