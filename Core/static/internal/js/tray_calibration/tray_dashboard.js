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

  /* ── chart colour palette ────────────────────────────────────────── */
  /*  Rotate through: Carbon Black, Tuscan Sun, Graphite, Alabaster,
      Soft Linen, mid-tones derived from the swatches              */
  const palette = [
    "#242423" /* Carbon Black      */,
    "#F5CB5C" /* Tuscan Sun        */,
    "#333533" /* Graphite          */,
    "#CFDBD5" /* Alabaster Grey    */,
    "#E8EDDF" /* Soft Linen        */,
    "#5a5c59" /* mid Graphite      */,
    "#a89040" /* dark Tuscan Sun   */,
    "#8c8c8a" /* light Graphite    */,
    "#c8b76a" /* pale Tuscan Sun   */,
    "#3d3f3c" /* deep Graphite     */,
  ];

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
    colors: palette,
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

  /* ── 2. Type-wise tray pie ───────────────────────────────────────── */
  const typeDonut = Highcharts.chart("trayTypeDonut", {
    chart: { type: "pie" },
    title: { text: "Type-wise Trays" },
    subtitle: {
      text: "Total : 0",
      align: "right",
      verticalAlign: "top",
      style: { fontWeight: "bold", fontSize: "13px", color: C.gold },
    },
    colors: palette,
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

  /* ── 3. Location-wise tray pie ───────────────────────────────────── */
  const locDonut = Highcharts.chart("trayLocDonut", {
    chart: { type: "pie" },
    title: { text: "Location-wise Trays" },
    subtitle: {
      text: "Total : 0",
      align: "right",
      verticalAlign: "top",
      style: { fontWeight: "bold", fontSize: "13px", color: C.graphite },
    },
    colors: palette,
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

  /* ── 4. Year schedule bar ────────────────────────────────────────── */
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
        color: "#242423" /* Carbon Black bars */,
        dataLabels: dataLabels,
      },
    ],
  });

  /* ── 5. Current-month status bar ─────────────────────────────────── */
  /*  Due Soon   → Tuscan Sun    #F5CB5C  (dark text)
      Overdue    → Carbon Black  #242423
      Scheduled  → Graphite      #333533
      No Plan    → Alabaster     #CFDBD5  (dark text)
      Completed  → dark gold     #a89040
      Approved   → Soft Linen    #E8EDDF  (dark text)             */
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
          { y: 0, color: "#F5CB5C" },
          { y: 0, color: "#242423" },
          { y: 0, color: "#333533" },
          { y: 0, color: "#CFDBD5" },
          { y: 0, color: "#a89040" },
          { y: 0, color: "#E8EDDF" },
        ],
      },
    ],
  });

  /* ── 6. Scheduled vs Completed last 12 months ────────────────────── */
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
      { name: "Scheduled", data: [], color: "#242423" } /* Carbon Black */,
      { name: "Completed", data: [], color: "#F5CB5C" } /* Tuscan Sun   */,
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
            { y: d.cm_due_soon || 0, color: "#F5CB5C" },
            { y: d.cm_overdue || 0, color: "#242423" },
            { y: d.cm_scheduled || 0, color: "#333533" },
            { y: d.cm_no_plan || 0, color: "#CFDBD5" },
            { y: d.cm_completed || 0, color: "#a89040" },
            { y: d.cm_approved || 0, color: "#E8EDDF" },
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

  /* ── fetch ───────────────────────────────────────────────────────── */
  if (apiUrl) {
    fetch(apiUrl)
      .then((r) => r.json())
      .then((d) => {
        if (!d.error) updateCharts(d);
      })
      .catch((e) => console.error("Tray dashboard load failed:", e));
  }
});
