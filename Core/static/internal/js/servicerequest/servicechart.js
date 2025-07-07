const months = JSON.parse(document.getElementById("months-data").textContent);
const createdData = JSON.parse(
  document.getElementById("created-data").textContent
);
const inProgressData = JSON.parse(
  document.getElementById("inprogress-data").textContent
);
const completedData = JSON.parse(
  document.getElementById("completed-data").textContent
);

const ctx = document.getElementById("serviceStatusChart").getContext("2d");

new Chart(ctx, {
  type: "line",
  data: {
    labels: months,
    datasets: [
      {
        label: "Created",
        data: createdData,
        borderColor: "#FFA500",
        backgroundColor: "rgba(255,165,0,0.15)",
        pointBackgroundColor: "#FFA500",
        borderWidth: 2.5,
        pointStyle: "rectRot",
        datalabels: {
          backgroundColor: "#FFA500",
          borderRadius: 6,
          color: "white",
          font: { weight: "bold", size: 15 },
        },
        tension: 0.3,
      },
      {
        label: "In Progress",
        data: inProgressData,
        borderColor: "#007bff",
        backgroundColor: "rgba(0,123,255,0.1)",
        pointBackgroundColor: "#007bff",
        borderWidth: 2.5,
        pointStyle: "circle",
        datalabels: {
          backgroundColor: "#007bff",
          borderRadius: 6,
          color: "white",
          font: { weight: "bold", size: 15 },
        },
        tension: 0.3,
      },
      {
        label: "Completed",
        data: completedData,
        borderColor: "#28a745",
        backgroundColor: "rgba(40,167,69,0.1)",
        pointBackgroundColor: "#28a745",
        borderWidth: 2.5,
        pointStyle: "rectRounded",
        datalabels: {
          backgroundColor: "#28a745",
          borderRadius: 6,
          color: "white",
          font: { size: 15, weight: "bold" },
          padding: 5,
          align: "top",
          anchor: "end",
          formatter: (val) => (val === 0 ? "" : val),
        },
        tension: 0.3,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: "top",
        labels: {
          boxWidth: 20,
          font: { size: 13, weight: "bold" },
          color: "#333",
        },
      },
      datalabels: {
        display: true,
        color: "#000",
        font: {
          weight: "bold",
          size: 11,
        },
        align: "top",
      },
      title: {
        display: true,
        text: "Monthly Service Request Status Trends",
        font: { size: 18, weight: "bold" },
        color: "#333",
        padding: { top: 10, bottom: 20 },
      },
      tooltip: {
        backgroundColor: "#000",
        titleColor: "#fff",
        bodyColor: "#fff",
      },
    },
    scales: {
      x: {
        title: {
          display: true,
          text: "Months",
          font: { weight: "bolder", size: 16 },
        },
        grid: {
          display: false,
        },
        ticks: {
          color: "#333",
          font: { size: 12 },
          padding: 30,
        },
      },
      y: {
        beginAtZero: true,
        min: 1,
        max: 20,
        ticks: {
          stepSize: 1, // Force every value from 1 to 20
          color: "#333",
          font: { size: 12 },
        },
        title: {
          display: true,
          text: "Counts",
          font: { weight: "bolder", size: 16 },
        },
        grid: {
          color: "rgba(0,0,0,0.05)",
        },
      },
    },
  },
  plugins: [ChartDataLabels],
});
