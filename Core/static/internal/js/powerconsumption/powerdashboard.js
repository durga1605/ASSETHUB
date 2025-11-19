let powerChart;
let currentHours = 24;

async function loadChartData(hours = 24) {
  try {
    showLoading();
    const response = await fetch(`{% url 'live_chart_data' %}?hours=${hours}`);
    const data = await response.json();
    console.log("Live data:", data); // DEBUG: shows DB data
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
    "#28a745",
    "#ffc107",
    "#dc3545",
    "#0d6efd",
    "#6f42c1",
    "#20c997",
    "#fd7e14",
    "#e83e8c",
    "#17a2b8",
    "#343a40",
  ];

  let colorIndex = 0;

  for (const [machineId, machineData] of Object.entries(machinesData)) {
    if (machineData.data && machineData.data.length > 0) {
      const color = colors[colorIndex % colors.length];

      datasets.push({
        label: `${machineId} (${machineData.machine_type})`,
        data: machineData.data.map((d) => ({
          x: moment(d.timestamp).toDate(),
          y: d.power_kwh,
        })),
        borderColor: color,
        backgroundColor: color + "33",
        borderWidth: 2,
        fill: false,
        tension: 0.3,
        pointRadius: 2,
        pointHoverRadius: 5,
      });

      colorIndex++;
    }
  }

  powerChart = new Chart(ctx, {
    type: "line",
    data: { datasets: datasets },
    options: {
      responsive: true,
      parsing: { xAxisKey: "x", yAxisKey: "y" },
      interaction: { mode: "index", intersect: false },
      scales: {
        x: {
          type: "time",
          time: { unit: "hour", displayFormats: { hour: "HH:mm" } },
          title: { display: true, text: "Time" },
          grid: { display: false },
        },
        y: {
          title: { display: true, text: "Power (kWh)" },
          beginAtZero: true,
        },
      },
      plugins: {
        legend: { position: "top" },
        tooltip: {
          callbacks: {
            label: (ctx) => `${ctx.dataset.label}: ${ctx.parsed.y} kWh`,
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
  console.log("Loading...");
}
function hideLoading() {
  console.log("Loaded.");
}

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
