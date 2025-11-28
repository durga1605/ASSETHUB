let powerChart, usageChart;
let currentHours = 24;

// ------------------- LIVE POWER CHART -------------------
async function loadChartData(hours = 24) {
  try {
    const res = await fetch(
      `/power/live-chart-data/?hours=${hours}&_=${Date.now()}`,
      { cache: "no-store" }
    );
    if (!res.ok) throw new Error("Network error");
    const data = await res.json();
    renderPowerChart(data);
  } catch (e) {
    console.error("Live chart error", e);
    renderPowerChart({});
  }
}

function renderPowerChart(machinesData) {
  const seriesList = Object.entries(machinesData).map(([id, m]) => ({
    name: id,
    data: m.data.map((d) => [
      new Date(d.timestamp).getTime(),
      Number(d.power_kwh || 0),
    ]),
    type: "line",
    tooltip: { valueSuffix: " kWh" },
  }));

  if (seriesList.length === 0)
    seriesList.push({
      name: "No Data",
      data: [],
      type: "line",
      color: "#cccccc",
    });

  if (powerChart) powerChart.destroy();

  powerChart = Highcharts.chart("powerChart", {
    chart: { zoomType: "x" },
    title: { text: "Live Power Consumption" },
    xAxis: { type: "datetime" },
    yAxis: { title: { text: "Power (kWh)" }, min: 0 },
    series: seriesList,
    plotOptions: {
      series: {
        cursor: "pointer",
        point: {
          events: {
            click: function () {
              window.location.href = `/power/machine/${this.series.name}/`;
            },
          },
        },
      },
    },
  });
}

function updateChartHours(hours) {
  currentHours = hours;
  loadChartData(hours);
}

// ------------------- USAGE HISTORY CHART -------------------
async function loadUsageChart(granularity, startDate, endDate) {
  try {
    const params = new URLSearchParams({
      granularity,
      start_date: startDate,
      end_date: endDate,
      _: Date.now(),
    });
    const res = await fetch(`/power/usage-data/?${params.toString()}`, {
      cache: "no-store",
    });
    if (!res.ok) throw new Error("Network error");
    const json = await res.json();
    renderUsageChart(json);
  } catch (e) {
    console.error("Usage chart error", e);
    renderUsageChart({ labels: [], series: {} });
  }
}

function renderUsageChart(json) {
  const labels = json.labels || [];
  const chartSeries = Object.keys(json.series || {}).map((name) => ({
    name,
    data: json.series[name].map((v) => Number(v || 0)),
    type: "column",
  }));

  if (usageChart) usageChart.destroy();
  usageChart = Highcharts.chart("usageHistoryChart", {
    chart: { type: "column" },
    title: { text: "Usage History" },
    xAxis: { categories: labels },
    yAxis: { title: { text: "Usage (kWh)" }, min: 0 },
    series: chartSeries.length
      ? chartSeries
      : [{ name: "No Data", data: [], type: "column", color: "#cccccc" }],
  });
}

// ------------------- DOM READY -------------------
document.addEventListener("DOMContentLoaded", () => {
  loadChartData(currentHours);
  setInterval(() => loadChartData(currentHours), 60000); // every 1 min

  document
    .getElementById("btn24H")
    ?.addEventListener("click", () => updateChartHours(24));
  document
    .getElementById("btn12H")
    ?.addEventListener("click", () => updateChartHours(12));
  document
    .getElementById("btn6H")
    ?.addEventListener("click", () => updateChartHours(6));

  document.getElementById("applyUsageFilter")?.addEventListener("click", () => {
    const gran = document.getElementById("granularity").value;
    const sd = document.getElementById("start_date").value;
    const ed = document.getElementById("end_date").value;
    if (gran && sd && ed) loadUsageChart(gran, sd, ed);
  });

  // default 30 days usage
  const today = new Date();
  const ago30 = new Date(today);
  ago30.setDate(today.getDate() - 30);
  document.getElementById("start_date").value = ago30
    .toISOString()
    .slice(0, 10);
  document.getElementById("end_date").value = today.toISOString().slice(0, 10);
  loadUsageChart(
    "day",
    document.getElementById("start_date").value,
    document.getElementById("end_date").value
  );
});
