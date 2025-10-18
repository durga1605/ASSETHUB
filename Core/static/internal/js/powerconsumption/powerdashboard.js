let powerChart;
let currentHours = 24;

async function loadChartData(hours = 24) {
  try {
    showLoading();
    const response = await fetch(`{% url 'live_chart_data' %}?hours=${hours}`);
    const data = await response.json();
    updateChart(data);
    hideLoading();
  } catch (error) {
    console.error("Error loading chart data:", error);
    hideLoading();
  }
}

function updateChart(machinesData) {
  const ctx = document.getElementById("powerChart").getContext("2d");

  if (powerChart) {
    powerChart.destroy();
  }

  const datasets = [];
  const colors = [
    "#667eea",
    "#764ba2",
    "#f093fb",
    "#f5576c",
    "#4facfe",
    "#00f2fe",
    "#43e97b",
    "#38f9d7",
    "#ffecd2",
    "#fcb69f",
  ];

  let colorIndex = 0;
  let allTimestamps = new Set();

  for (const [machineId, machineData] of Object.entries(machinesData)) {
    if (machineData.data && machineData.data.length > 0) {
      const timestamps = machineData.data.map((d) => d.timestamp);
      const powerValues = machineData.data.map((d) => d.power_kwh);

      timestamps.forEach((ts) => allTimestamps.add(ts));

      datasets.push({
        label: `${machineId} (${machineData.machine_type})`,
        data: powerValues,
        borderColor: colors[colorIndex % colors.length],
        backgroundColor: colors[colorIndex % colors.length] + "20",
        borderWidth: 2,
        fill: false,
        tension: 0.4,
        pointRadius: 2,
        pointHoverRadius: 5,
      });

      colorIndex++;
    }
  }

  const sortedTimestamps = Array.from(allTimestamps).sort();
  const formattedLabels = sortedTimestamps.map((ts) =>
    moment(ts).format("HH:mm")
  );

  powerChart = new Chart(ctx, {
    type: "line",
    data: {
      labels: formattedLabels,
      datasets: datasets,
    },
    options: {
      responsive: true,
      interaction: { mode: "index", intersect: false },
      scales: {
        x: {
          title: { display: true, text: "Time" },
          grid: { display: false },
        },
        y: {
          title: { display: true, text: "Power Consumption (kWh)" },
          beginAtZero: true,
        },
      },
      plugins: {
        legend: { position: "top" },
        tooltip: {
          callbacks: {
            label: function (context) {
              return `${context.dataset.label}: ${context.parsed.y} kWh`;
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

function showLoading() {
  console.log("Loading data...");
}

function hideLoading() {
  console.log("Data loaded");
}

// Auto-load data and bind button events
document.addEventListener("DOMContentLoaded", function () {
  loadChartData(currentHours);
  setInterval(() => loadChartData(currentHours), 300000);

  document
    .getElementById("btn24H")
    .addEventListener("click", () => updateChartHours(24));
  document
    .getElementById("btn12H")
    .addEventListener("click", () => updateChartHours(12));
  document
    .getElementById("btn6H")
    .addEventListener("click", () => updateChartHours(6));
});
