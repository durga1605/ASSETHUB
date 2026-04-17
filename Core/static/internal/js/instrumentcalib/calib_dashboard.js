document.addEventListener("DOMContentLoaded", () => {
  const dataElement = document.getElementById("calib-dashboard-data");
  const dataset = dataElement
    ? JSON.parse(dataElement.textContent || "{}")
    : {};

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

  const scheduledSeries = Array.isArray(dataset.scheduled_series)
    ? dataset.scheduled_series
    : [];
  const scheduledTotal = scheduledSeries.reduce(
    (sum, val) => sum + Number(val || 0),
    0,
  );
  const donutValues = dataset.donut || {};
  const donutTotal =
    Number(donutValues.PASS || 0) +
    Number(donutValues.FAIL || 0) +
    Number(donutValues.SERVICE || 0) +
    Number(donutValues.STO || 0);

  Highcharts.chart("donutChart", {
    chart: { type: "pie" },
    title: { text: "Current Month Result" },
    subtitle: {
      text: `Total : ${donutTotal}`,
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
          { name: "PASS", y: Number(donutValues.PASS || 0), color: "#6E0E0A" },
          { name: "FAIL", y: Number(donutValues.FAIL || 0), color: "#b02a37" },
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

  Highcharts.chart("scheduledChart", {
    chart: { type: "column" },
    title: { text: `${dataset.year || ""} Scheduled` },
    subtitle: {
      text: `Total : ${scheduledTotal}`,
      align: "right",
      verticalAlign: "top",
      style: {
        fontWeight: "bold",
        fontSize: "14px",
        color: "#124E78",
      },
    },
    xAxis: {
      categories: Array.isArray(dataset.months) ? dataset.months : [],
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
        data: scheduledSeries,
        color: "#124E78",
        dataLabels: barValueLabels,
      },
    ],
  });

  Highcharts.chart("scheduledCompletedChart", {
    chart: { type: "column" },
    title: { text: "Scheduled vs Completed (Last 12 Months)" },
    xAxis: {
      categories: Array.isArray(dataset.months_12) ? dataset.months_12 : [],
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
        data: Array.isArray(dataset.scheduled_12_series)
          ? dataset.scheduled_12_series
          : [],
        color: "#124E78",
      },
      {
        name: "Completed",
        data: Array.isArray(dataset.completed_12_series)
          ? dataset.completed_12_series
          : [],
        color: "#6E0E0A",
      },
    ],
  });

  Highcharts.chart("currentStatusChart", {
    chart: { type: "column" },
    title: { text: "Current Month Status" },
    xAxis: {
      categories: Array.isArray(dataset.current_status_labels)
        ? dataset.current_status_labels
        : [],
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
          { y: Number(dataset.cm_due_soon || 0), color: "#F2BB05" },
          { y: Number(dataset.cm_overdue || 0), color: "#D74E09" },
          { y: Number(dataset.cm_scheduled || 0), color: "#124E78" },
          { y: Number(dataset.cm_pending || 0), color: "#F0F0C9" },
          { y: Number(dataset.cm_completed || 0), color: "#6E0E0A" },
          { y: Number(dataset.cm_approved || 0), color: "#198754" },
        ],
      },
    ],
  });

  const gaugeData = Array.isArray(dataset.gauge_donut)
    ? dataset.gauge_donut
    : [];
  const gaugeTotal = gaugeData.reduce((sum, p) => sum + (Number(p.y) || 0), 0);

  Highcharts.chart("gaugeDonutChart", {
    chart: { type: "pie" },
    title: { text: "Gauge-wise Instruments" },
    subtitle: {
      text: `Total : ${gaugeTotal}`,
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
        data: gaugeData,
      },
    ],
  });

  const locationData = Array.isArray(dataset.location_donut)
    ? dataset.location_donut
    : [];
  const partSelect = document.getElementById("partFilter");
  const parts = [
    ...new Set(locationData.map((p) => p.part_no).filter(Boolean)),
  ];

  parts.forEach((p) => {
    const opt = document.createElement("option");
    opt.value = p;
    opt.textContent = p;
    partSelect.appendChild(opt);
  });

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

  renderLocationChart(locationData);

  partSelect.addEventListener("change", function () {
    const part = this.value;
    if (!part) {
      renderLocationChart(locationData);
      return;
    }
    const filtered = locationData.filter((p) => p.part_no === part);
    renderLocationChart(filtered);
  });

  document
    .getElementById("clearPartFilter")
    .addEventListener("click", function () {
      partSelect.value = "";
      renderLocationChart(locationData);
    });

  document.querySelectorAll(".kpi-card").forEach((card) => {
    card.addEventListener("click", function () {
      if (this.dataset.link) {
        window.location.href = this.dataset.link;
        return;
      }
      if (this.dataset.status) {
        const baseUrl = dataset.instrument_list_url || "#";
        const status = this.dataset.status;
        window.location.href = `${baseUrl}?status=${encodeURIComponent(status)}`;
      }
    });
  });
});
