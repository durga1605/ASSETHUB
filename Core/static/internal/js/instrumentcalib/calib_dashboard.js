document.addEventListener("DOMContentLoaded", function () {
  // Monthly Chart
  const monthlyLabels = window.monthlyData.labels;
  const monthlyValues = window.monthlyData.values;

  new Chart(document.getElementById("monthlyChart"), {
    type: "bar",
    data: {
      labels: monthlyLabels,
      datasets: [
        {
          label: "Calibrations",
          data: monthlyValues,
          backgroundColor: [
            "#003844",
            "#006C67",
            "#F194B4",
            "#FFB100",
            "#FFEBC6",
          ],
          borderRadius: 8,
        },
      ],
    },
  });

  // Status Chart
  const statusLabels = window.statusData.labels;
  const statusValues = window.statusData.values;

  new Chart(document.getElementById("statusChart"), {
    type: "doughnut",
    data: {
      labels: statusLabels,
      datasets: [
        {
          data: statusValues,
          backgroundColor: [
            "#006C67",
            "#F194B4",
            "#FFB100",
            "#FFEBC6",
            "#003844",
          ],
        },
      ],
    },
  });

  // Datatables
  $("#overduetable").DataTable();
  $("#upcomingduestable").DataTable();
});
