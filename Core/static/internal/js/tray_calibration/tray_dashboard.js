/* Tray Calibration Dashboard — Highcharts
   Palette: #CFDBD5 Alabaster Grey | #E8EDDF Soft Linen
            #F5CB5C Tuscan Sun     | #242423 Carbon Black | #333533 Graphite
*/
document.addEventListener("DOMContentLoaded", () => {
  const apiEl = document.getElementById("tray-dashboard-api");
  const apiUrl = apiEl ? apiEl.dataset.url : null;

  Highcharts.setOptions({ credits: { enabled: false } });

  /* ── shared axis label style ─────────────────────────────────────── */
  const axisBold = {
    style: { fontWeight: "bold", fontSize: "11px", color: "#242423" },
  };

  const dataLabels = {
    enabled: true,
    formatter: function () {
      return this.y > 0 ? this.y : null;
    },
    style: { fontWeight: "bold", fontSize: "11px", color: "#242423" },
  };

  /* ── 5 distinct colour palettes for 5 pie charts ────────────────── */
  const paletteBlue = ["#002463", "#1e5fbf", "#4d8ad9", "#8bb8e8", "#b8d4f0"];
  const paletteGreen = ["#15803d", "#22c55e", "#4ade80", "#86efac", "#bbf7d0"];
  const paletteRed = ["#fb3640", "#ff6b6b", "#ff8787", "#ffa3a3", "#ffc9c9"];
  const palettePurple = ["#6f42c1", "#8b5cf6", "#a78bfa", "#c4b5fd", "#ddd6fe"];
  const paletteGold = ["#a89040", "#F5CB5C", "#f5d78e", "#f9e4b7", "#fdf1d0"];

  /* subtitle accent colours (one per chart) */
  const C = { carbon: "#242423", gold: "#a89040", graphite: "#333533" };

  /* ── 1. Current-month result donut ──────────────────────────────── */
  const resultDonut = Highcharts.chart("trayResultDonut", {
    chart: { type: "pie" },
    title: { text: "Current Month Result" },
    subtitle: {
      text: "Total : 0",
      align: "right",
      verticalAlign: "top",
      style: { fontWeight: "bold", fontSize: "13px", color: C.carbon },
    },
    colors: paletteBlue,
    plotOptions: {
      pie: {
        innerSize: "60%",
        dataLabels: {
          enabled: true,
          formatter: function () {
            return this.y > 0 ? `<b>${this.point.name}</b><br>${this.y}` : null;
          },
          style: {
            fontWeight: "bold",
            fontSize: "11px",
            textOutline: "none",
            color: C.carbon,
          },
        },
      },
    },
    tooltip: { enabled: false },
    series: [{ name: "Count", data: [] }],
  });

  /* ── 2. Type-wise tray donut ────────────────────────────────────── */
  const typeDonut = Highcharts.chart("trayTypeDonut", {
    chart: { type: "pie" },
    title: { text: "Type-wise Trays" },
    subtitle: {
      text: "Total : 0",
      align: "right",
      verticalAlign: "top",
      style: { fontWeight: "bold", fontSize: "13px", color: C.gold },
    },
    colors: paletteGreen,
    plotOptions: {
      pie: {
        innerSize: "60%",
        dataLabels: {
          enabled: true,
          format: "<b>{point.name}</b><br>{point.y}",
          style: { fontSize: "11px", textOutline: "none", color: C.carbon },
        },
      },
    },
    tooltip: { enabled: false },
    series: [{ name: "Count", data: [] }],
  });

  /* ── 3. Location-wise tray donut ────────────────────────────────── */
  const locDonut = Highcharts.chart("trayLocDonut", {
    chart: { type: "pie" },
    title: { text: "Location-wise Trays" },
    subtitle: {
      text: "Total : 0",
      align: "right",
      verticalAlign: "top",
      style: { fontWeight: "bold", fontSize: "13px", color: C.graphite },
    },
    colors: palettePurple,
    plotOptions: {
      pie: {
        innerSize: "60%",
        dataLabels: {
          enabled: true,
          format: "<b>{point.name}</b><br>{point.y}",
          style: { fontSize: "11px", textOutline: "none", color: C.carbon },
        },
      },
    },
    tooltip: { enabled: false },
    series: [{ name: "Count", data: [] }],
  });

  const issRecLabelFormatter = function () {
    const p = this.point;
    if (!p.y) return null;
    return (
      `<b>${p.name}</b><br>` +
      `<span style="color:#fb3640">Iss: ${p.issued || 0}</span><br>` +
      `<span style="color:#15803d">Rec: ${p.received || 0}</span>`
    );
  };

  /* ── 4. Monthly issued/received pie ─────────────────────────────── */
  const monthlyIssued = Highcharts.chart("trayMonthlyIssued", {
    chart: { type: "pie" },
    title: { text: "Monthly Trend Iss/Rec" },
    subtitle: {
      text: "Iss: 0 | Rec: 0",
      align: "right",
      verticalAlign: "top",
      style: { fontWeight: "bold", fontSize: "11px", color: C.carbon },
    },
    colors: paletteRed,
    plotOptions: {
      pie: {
        innerSize: "40%",
        dataLabels: {
          enabled: true,
          formatter: issRecLabelFormatter,
          style: { fontSize: "10px", textOutline: "none", color: C.carbon },
        },
      },
    },
    tooltip: { enabled: false },
    series: [{ name: "Iss/Rec", data: [] }],
  });

  /* ── 5. Day-wise issued/received pie ────────────────────────────── */
  const dayIssued = Highcharts.chart("trayDayIssued", {
    chart: { type: "pie" },
    title: { text: "Day-wise Trend Iss/Rec" },
    subtitle: {
      text: "Iss: 0 | Rec: 0",
      align: "right",
      verticalAlign: "top",
      style: { fontWeight: "bold", fontSize: "11px", color: C.gold },
    },
    colors: paletteGold,
    plotOptions: {
      pie: {
        innerSize: "40%",
        dataLabels: {
          enabled: true,
          formatter: issRecLabelFormatter,
          style: { fontSize: "10px", textOutline: "none", color: C.carbon },
        },
      },
    },
    tooltip: { enabled: false },
    series: [{ name: "Iss/Rec", data: [] }],
  });

  /* ── 6. Year schedule bar ────────────────────────────────────────── */
  const schedBar = Highcharts.chart("traySchedBar", {
    chart: { type: "column" },
    title: { text: `${new Date().getFullYear()} Schedule` },
    subtitle: {
      text: "Total : 0",
      align: "right",
      verticalAlign: "top",
      style: { fontWeight: "bold", fontSize: "13px", color: C.carbon },
    },
    xAxis: { categories: [], labels: axisBold },
    yAxis: {
      title: { text: "Count", style: axisBold.style },
      labels: axisBold,
      allowDecimals: false,
    },
    series: [
      {
        name: "Scheduled",
        data: [],
        color: "#fb3640" /* Strawberry Red */,
        dataLabels: dataLabels,
      },
    ],
  });

  /* ── 7. Current-month status bar ─────────────────────────────────── */
  const cmStatusBar = Highcharts.chart("trayCmStatusBar", {
    chart: { type: "column" },
    title: { text: "Current Month Status" },
    xAxis: {
      categories: [
        "Due Soon",
        "Overdue",
        "Scheduled",
        "No Plan",
        "Completed",
        "Approved",
      ],
      labels: axisBold,
    },
    yAxis: {
      title: { text: "Count", style: axisBold.style },
      labels: axisBold,
      allowDecimals: false,
    },
    plotOptions: { column: { dataLabels: dataLabels } },
    series: [
      {
        showInLegend: false,
        data: [
          { y: 0, color: "#605f5e" } /* Charcoal */,
          { y: 0, color: "#247ba0" } /* Cerulean */,
          { y: 0, color: "#fb3640" } /* Strawberry Red */,
          { y: 0, color: "#6c757d" } /* Gray */,
          { y: 0, color: "#e2e2e2" } /* Alabaster Grey */,
          { y: 0, color: "#6f42c1" } /* Purple */,
        ],
      },
    ],
  });

  /* ── 8. Scheduled vs Completed last 12 months ────────────────────── */
  const schedVsComp = Highcharts.chart("traySchedVsComp", {
    chart: { type: "column" },
    title: { text: "Schedule vs Completed (Last 12 Months)" },
    xAxis: { categories: [], labels: axisBold },
    yAxis: {
      title: { text: "Count", style: axisBold.style },
      labels: axisBold,
      allowDecimals: false,
    },
    plotOptions: { column: { dataLabels: dataLabels } },
    series: [
      { name: "Scheduled", data: [], color: "#fb3640" } /* Strawberry Red */,
      { name: "Completed", data: [], color: "#e2e2e2" } /* Alabaster Grey */,
    ],
  });

  /* ── update all charts from API response ─────────────────────────── */
  function updateCharts(d) {
    resultDonut.update({
      subtitle: { text: `Total : ${d.cm_total || 0}` },
      series: [{ data: d.donut_data || [] }],
    });

    const typeTotal = (d.type_donut || []).reduce((s, p) => s + (p.y || 0), 0);
    typeDonut.update({
      subtitle: { text: `Total : ${typeTotal}` },
      series: [{ data: d.type_donut || [] }],
    });

    const locTotal = (d.loc_donut || []).reduce((s, p) => s + (p.y || 0), 0);
    locDonut.update({
      subtitle: { text: `Total : ${locTotal}` },
      series: [{ data: d.loc_donut || [] }],
    });

    const monthlyTotals = d.monthly_iss_rec_total || { issued: 0, received: 0 };
    monthlyIssued.update({
      subtitle: {
        text: `Iss: ${monthlyTotals.issued} | Rec: ${monthlyTotals.received}`,
      },
      series: [{ data: d.monthly_iss_rec || [] }],
    });

    const dayTotals = d.day_iss_rec_total || { issued: 0, received: 0 };
    dayIssued.update({
      subtitle: {
        text: `Iss: ${dayTotals.issued} | Rec: ${dayTotals.received}`,
      },
      series: [{ data: d.day_iss_rec || [] }],
    });

    const schedTotal = (d.scheduled_series || []).reduce((s, v) => s + v, 0);
    schedBar.update({
      title: { text: `${d.year || ""} Schedule` },
      subtitle: { text: `Total : ${schedTotal}` },
      xAxis: { categories: d.months_labels || [] },
      series: [{ data: d.scheduled_series || [] }],
    });

    cmStatusBar.update({
      series: [
        {
          data: [
            { y: d.cm_due_soon || 0, color: "#605f5e" },
            { y: d.cm_overdue || 0, color: "#247ba0" },
            { y: d.cm_scheduled || 0, color: "#fb3640" },
            { y: d.cm_no_plan || 0, color: "#6c757d" },
            { y: d.cm_completed || 0, color: "#e2e2e2" },
            { y: d.cm_approved || 0, color: "#6f42c1" },
          ],
        },
      ],
    });

    schedVsComp.update({
      xAxis: { categories: d.months_12_labels || [] },
      series: [
        { data: d.scheduled_12_series || [] },
        { data: d.completed_12_series || [] },
      ],
    });
  }

  /* ── KPI card click-through ─────────────────────────────────────── */
  document.querySelectorAll(".kpi-card[data-link]").forEach(function (card) {
    card.addEventListener("click", function () {
      window.location.href = this.dataset.link;
    });
  });

  /* ── filter toggle ───────────────────────────────────────────────── */
  const filterToggle = document.getElementById("filterToggle");
  const dateFilter = document.getElementById("dateFilter");
  if (filterToggle && dateFilter) {
    filterToggle.addEventListener("click", function () {
      const isHidden = dateFilter.style.display === "none";
      dateFilter.style.display = isHidden ? "block" : "none";
    });
  }

  function buildApiUrl() {
    const url = new URL(apiUrl, window.location.origin);
    const start = document.getElementById("filter_start_date")?.value;
    const end = document.getElementById("filter_end_date")?.value;
    const location = document.getElementById("stockLocationFilter")?.value;

    if (start && end) {
      url.searchParams.set("start_date", start);
      url.searchParams.set("end_date", end);
    }
    if (location) {
      url.searchParams.set("location_id", location);
    }
    return url;
  }

  function fetchDashboardData() {
    if (!apiUrl) return;
    fetch(buildApiUrl().toString())
      .then((r) => r.json())
      .then((d) => {
        if (!d.error) updateCharts(d);
      })
      .catch((e) => console.error("Dashboard fetch failed:", e));
  }

  function applyDateFilter() {
    const start = document.getElementById("filter_start_date").value;
    const end = document.getElementById("filter_end_date").value;
    if (!start || !end) {
      Swal.fire(
        "Missing Dates",
        "Please select both start and end dates.",
        "warning",
      );
      return;
    }
    fetchDashboardData();
  }

  function clearDateFilter() {
    document.getElementById("filter_start_date").value = "";
    document.getElementById("filter_end_date").value = "";
    fetchDashboardData();
  }

  const applyBtn = document.getElementById("applyDateFilter");
  const clearBtn = document.getElementById("clearDateFilter");
  const locationFilter = document.getElementById("stockLocationFilter");
  if (applyBtn) applyBtn.addEventListener("click", applyDateFilter);
  if (clearBtn) clearBtn.addEventListener("click", clearDateFilter);
  if (locationFilter) {
    locationFilter.addEventListener("change", fetchDashboardData);
  }

  /* ── fetch ───────────────────────────────────────────────────────── */
  fetchDashboardData();
});
