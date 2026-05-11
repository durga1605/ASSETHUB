document.addEventListener("DOMContentLoaded", () => {
  const dataElement = document.getElementById("calib-dashboard-data");
  const dataset = dataElement
    ? JSON.parse(dataElement.textContent || "{}")
    : {};
  const apiElement = document.getElementById("calib-dashboard-api");
  const apiUrl = apiElement ? apiElement.dataset.url : null;

  Highcharts.setOptions({ credits: { enabled: false } });

  const donutColors = [
    "#124E78",
    "#0d6efd",
    "#198754",
    "#F2BB05",
    "#D74E09",
    "#b02a37",
    "#6E0E0A",
    "#ffc107",
    "#328ba7",
  ];

  const axisBold = {
    style: {
      fontWeight: "bold",
      fontSize: "12px",
      color: "#000",
    },
  };

  const barValueLabels = {
    enabled: true,
    formatter: function () {
      return this.y > 0 ? this.y : null;
    },
    style: {
      fontWeight: "bold",
      fontSize: "11px",
      color: "#000",
    },
  };

  const emptyChartData = {
    donut: { PASS: 0, FAIL: 0, SERVICE: 0, STO: 0 },
    scheduled_series: Array.from({ length: 12 }, () => 0),
    months: Array.from(
      { length: 12 },
      (_, i) =>
        `${["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][i]}`,
    ),
    months_12: Array.from({ length: 12 }, () => ""),
    scheduled_12_series: Array.from({ length: 12 }, () => 0),
    completed_12_series: Array.from({ length: 12 }, () => 0),
    current_status_labels: [
      "Due Soon",
      "Over Due",
      "Scheduled",
      "Pending",
      "Completed",
      "Approved",
    ],
    cm_due_soon: 0,
    cm_overdue: 0,
    cm_scheduled: 0,
    cm_pending: 0,
    cm_completed: 0,
    cm_approved: 0,
    gauge_donut: [],
    location_donut: [],
    year: new Date().getFullYear(),
  };

  const donutChart = Highcharts.chart("donutChart", {
    chart: { type: "pie" },
    title: { text: "Current Month Result" },
    subtitle: {
      text: "Total : 0",
      align: "right",
      verticalAlign: "top",
      style: {
        fontWeight: "bold",
        fontSize: "14px",
        color: "#124E78",
      },
    },
    plotOptions: {
      pie: {
        innerSize: "65%",
        dataLabels: {
          enabled: true,
          formatter: function () {
            return this.y > 0 ? `<b>${this.point.name}</b><br>${this.y}` : null;
          },
          style: {
            fontWeight: "bold",
            fontSize: "12px",
            textOutline: "none",
            color: "#124E78",
          },
        },
      },
    },
    tooltip: { enabled: false },
    series: [
      {
        data: [
          { name: "PASS", y: 0, color: "#6E0E0A" },
          { name: "FAIL", y: 0, color: "#b02a37" },
          { name: "SERVICE", y: 0, color: "#F2BB05" },
          { name: "STO", y: 0, color: "#328ba7" },
        ],
      },
    ],
  });

  const scheduledChart = Highcharts.chart("scheduledChart", {
    chart: { type: "column" },
    title: { text: `${emptyChartData.year} Scheduled` },
    subtitle: {
      text: "Total : 0",
      align: "right",
      verticalAlign: "top",
      style: {
        fontWeight: "bold",
        fontSize: "14px",
        color: "#124E78",
      },
    },
    xAxis: {
      categories: emptyChartData.months,
      labels: axisBold,
    },
    yAxis: {
      title: {
        text: "Count",
        style: axisBold.style,
      },
      labels: axisBold,
      allowDecimals: false,
    },
    series: [
      {
        name: "Scheduled",
        data: emptyChartData.scheduled_series,
        color: "#124E78",
        dataLabels: barValueLabels,
      },
    ],
  });

  const scheduledCompletedChart = Highcharts.chart("scheduledCompletedChart", {
    chart: { type: "column" },
    title: { text: "Scheduled vs Completed (Last 12 Months)" },
    xAxis: {
      categories: emptyChartData.months_12,
      labels: axisBold,
    },
    yAxis: {
      title: { text: "Count", style: axisBold.style },
      labels: axisBold,
      allowDecimals: false,
    },
    plotOptions: {
      column: {
        dataLabels: barValueLabels,
      },
    },
    series: [
      {
        name: "Scheduled",
        data: emptyChartData.scheduled_12_series,
        color: "#124E78",
      },
      {
        name: "Completed",
        data: emptyChartData.completed_12_series,
        color: "#6E0E0A",
      },
    ],
  });

  const currentStatusChart = Highcharts.chart("currentStatusChart", {
    chart: { type: "column" },
    title: { text: "Current Month Status" },
    xAxis: {
      categories: emptyChartData.current_status_labels,
      labels: axisBold,
    },
    yAxis: {
      title: { text: "Count", style: axisBold.style },
      labels: axisBold,
      allowDecimals: false,
    },
    plotOptions: {
      column: {
        dataLabels: barValueLabels,
      },
    },
    series: [
      {
        data: [
          { y: 0, color: "#F2BB05" },
          { y: 0, color: "#D74E09" },
          { y: 0, color: "#124E78" },
          { y: 0, color: "#F0F0C9" },
          { y: 0, color: "#6E0E0A" },
          { y: 0, color: "#198754" },
        ],
      },
    ],
  });

  const gaugeDonutChart = Highcharts.chart("gaugeDonutChart", {
    chart: { type: "pie" },
    title: { text: "Gauge-wise Instruments" },
    subtitle: {
      text: "Total : 0",
      align: "right",
      verticalAlign: "top",
      style: {
        fontWeight: "bold",
        fontSize: "14px",
        color: "#124E78",
      },
    },
    colors: donutColors,
    plotOptions: {
      pie: {
        innerSize: "65%",
        borderWidth: 0,
        dataLabels: {
          enabled: true,
          format: "<b>{point.name}</b><br>{point.y}",
          style: {
            fontSize: "12px",
            textOutline: "none",
            color: "#124E78",
          },
        },
      },
    },
    tooltip: { enabled: false },
    series: [
      {
        name: "Count",
        data: [],
      },
    ],
  });

  const partSelect = document.getElementById("partFilter");
  let currentLocationData = [];

  function aggregateByLocation(data) {
    const map = {};
    data.forEach((p) => {
      if (!map[p.name]) map[p.name] = 0;
      map[p.name] += Number(p.y || 0);
    });
    return Object.entries(map).map(([name, total]) => ({ name, y: total }));
  }

  function renderLocationChart(raw) {
    const data = aggregateByLocation(raw);
    const total = data.reduce((s, p) => s + (Number(p.y) || 0), 0);
    Highcharts.chart("locationDonutChart", {
      chart: { type: "pie" },
      title: { text: "Location-wise Instruments" },
      subtitle: {
        text: `Total : ${total}`,
        align: "right",
        verticalAlign: "top",
        style: {
          fontWeight: "bold",
          fontSize: "14px",
          color: "#124E78",
        },
      },
      colors: donutColors,
      plotOptions: {
        pie: {
          innerSize: "65%",
          dataLabels: {
            enabled: true,
            format: "<b>{point.name}</b><br>{point.y}",
            style: {
              fontSize: "12px",
              textOutline: "none",
              color: "#124E78",
            },
          },
        },
      },
      tooltip: { enabled: false },
      series: [{ name: "Count", data }],
    });
  }

  renderLocationChart(currentLocationData);

  function populatePartSelect(locationData) {
    partSelect.innerHTML = '<option value="">All Parts</option>';
    const parts = [
      ...new Set(locationData.map((p) => p.part_no).filter(Boolean)),
    ];
    parts.forEach((p) => {
      const opt = document.createElement("option");
      opt.value = p;
      opt.textContent = p;
      partSelect.appendChild(opt);
    });
  }

  partSelect.addEventListener("change", function () {
    const part = this.value;
    if (!part) {
      renderLocationChart(currentLocationData);
      return;
    }
    const filtered = currentLocationData.filter((p) => p.part_no === part);
    renderLocationChart(filtered);
  });

  document
    .getElementById("clearPartFilter")
    .addEventListener("click", function () {
      partSelect.value = "";
      renderLocationChart(currentLocationData);
    });

  function bindKpiCards(datasetToUse) {
    document.querySelectorAll(".kpi-card").forEach((card) => {
      card.addEventListener("click", function () {
        if (this.dataset.link) {
          window.location.href = this.dataset.link;
          return;
        }
        if (this.dataset.status) {
          const baseUrl = datasetToUse.instrument_list_url || "#";
          const status = this.dataset.status;
          window.location.href = `${baseUrl}?status=${encodeURIComponent(status)}`;
        }
      });
    });
  }

  bindKpiCards(dataset);

  function updateCharts(data) {
    const donutValues = data.donut || {};
    const donutTotal =
      Number(donutValues.PASS || 0) +
      Number(donutValues.FAIL || 0) +
      Number(donutValues.SERVICE || 0) +
      Number(donutValues.STO || 0);

    donutChart.update({
      subtitle: { text: `Total : ${donutTotal}` },
      series: [
        {
          data: [
            {
              name: "PASS",
              y: Number(donutValues.PASS || 0),
              color: "#6E0E0A",
            },
            {
              name: "FAIL",
              y: Number(donutValues.FAIL || 0),
              color: "#b02a37",
            },
            {
              name: "SERVICE",
              y: Number(donutValues.SERVICE || 0),
              color: "#F2BB05",
            },
            { name: "STO", y: Number(donutValues.STO || 0), color: "#328ba7" },
          ],
        },
      ],
    });

    const scheduledTotal = Array.isArray(data.scheduled_series)
      ? data.scheduled_series.reduce((sum, val) => sum + Number(val || 0), 0)
      : 0;

    scheduledChart.update({
      title: { text: `${data.year || ""} Scheduled` },
      subtitle: { text: `Total : ${scheduledTotal}` },
      xAxis: { categories: data.months || emptyChartData.months },
      series: [
        { data: data.scheduled_series || emptyChartData.scheduled_series },
      ],
    });

    scheduledCompletedChart.update({
      xAxis: { categories: data.months_12 || emptyChartData.months_12 },
      series: [
        {
          data: data.scheduled_12_series || emptyChartData.scheduled_12_series,
        },
        {
          data: data.completed_12_series || emptyChartData.completed_12_series,
        },
      ],
    });

    currentStatusChart.update({
      xAxis: {
        categories:
          data.current_status_labels || emptyChartData.current_status_labels,
      },
      series: [
        {
          data: [
            { y: Number(data.cm_due_soon || 0), color: "#F2BB05" },
            { y: Number(data.cm_overdue || 0), color: "#D74E09" },
            { y: Number(data.cm_scheduled || 0), color: "#124E78" },
            { y: Number(data.cm_pending || 0), color: "#F0F0C9" },
            { y: Number(data.cm_completed || 0), color: "#6E0E0A" },
            { y: Number(data.cm_approved || 0), color: "#198754" },
          ],
        },
      ],
    });

    gaugeDonutChart.update({
      subtitle: {
        text: `Total : ${data.gauge_donut ? data.gauge_donut.reduce((sum, p) => sum + (Number(p.y) || 0), 0) : 0}`,
      },
      series: [{ data: data.gauge_donut || [] }],
    });

    currentLocationData = data.location_donut || [];
    renderLocationChart(currentLocationData);
    populatePartSelect(currentLocationData);
  }

  function fetchChartData() {
    if (!apiUrl) {
      return;
    }

    fetch(apiUrl)
      .then((response) => response.json())
      .then((data) => {
        if (data.error) {
          throw new Error(data.error);
        }
        updateCharts(data);
      })
      .catch((error) => {
        console.error("Calibration dashboard data load failed:", error);
      });
  }

  fetchChartData();
});
