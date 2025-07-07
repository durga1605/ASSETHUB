$(document).ready(function () {
  new SlimSelect({
    select: "#machine",
  });
});

document.addEventListener("DOMContentLoaded", function () {
  flatpickr("#toDate", {
    dateFormat: "Y-m-d",
    allowInput: true,
  });

  flatpickr("#fromDate", {
    dateFormat: "Y-m-d",
    allowInput: true,
  });
});

function loadChart() {
  const machineSelect = document.getElementById("machine");
  const selectedMachines = Array.from(machineSelect.selectedOptions).map(
    (opt) => opt.value
  );
  const fromDate = document.getElementById("fromDate").value;
  const toDate = document.getElementById("toDate").value;

  if (!selectedMachines.length) {
    alert("Please select at least one machine.");
    return;
  }
  if (!fromDate || !toDate || new Date(fromDate) > new Date(toDate)) {
    alert("Please select a valid date range.");
    return;
  }

  const start = new Date(fromDate);
  const end = new Date(toDate);
  const dateList = [];
  while (start <= end) {
    dateList.push(start.toISOString().split("T")[0]);
    start.setDate(start.getDate() + 1);
  }
  const gradients = [
    {
      linearGradient: { x1: 0, y1: 0, x2: 1, y2: 1 },
      stops: [
        [0, "#00C9A7"],
        [1, "#92FE9D"],
      ], // Teal → Light Green
    },
    {
      linearGradient: { x1: 0, y1: 0, x2: 1, y2: 1 },
      stops: [
        [0, "#6A82FB"],
        [1, "#FC5C7D"],
      ], // Blue → Pinkish (slight accent)
    },
    {
      linearGradient: { x1: 0, y1: 0, x2: 1, y2: 1 },
      stops: [
        [0, "#43CEA2"],
        [1, "#185A9D"],
      ], // Mint → Deep Blue
    },
    {
      linearGradient: { x1: 0, y1: 0, x2: 1, y2: 1 },
      stops: [
        [0, "#38F9D7"],
        [1, "#43E97B"],
      ], // Aqua → Fresh Green
    },
    {
      linearGradient: { x1: 0, y1: 0, x2: 1, y2: 1 },
      stops: [
        [0, "#3CA55C"],
        [1, "#B5AC49"],
      ], // Jungle Green → Olive Green
    },
    {
      linearGradient: { x1: 0, y1: 0, x2: 1, y2: 1 },
      stops: [
        [0, "#2BC0E4"],
        [1, "#EAECC6"],
      ], // Sky Blue → Pale
    },
    {
      linearGradient: { x1: 0, y1: 0, x2: 1, y2: 1 },
      stops: [
        [0, "#00F260"],
        [1, "#0575E6"],
      ], // Neon Green → Royal Blue
    },
  ];

  const machineSeries = selectedMachines.map((machine, idx) => {
    const values = dateList.map(() => Math.floor(Math.random() * 200) + 50);
    return {
      name: machine,
      data: values,
      type: "column",
      color: gradients[idx % gradients.length],
    };
  });

  const dailyAverages = dateList.map((_, i) => {
    let sum = 0;
    for (let m of machineSeries) sum += m.data[i];
    return +(sum / selectedMachines.length).toFixed(2);
  });

  const averageLine = {
    type: "line",
    name: "Daily Avg",
    data: dailyAverages,
    color: "#ff7675",
    marker: {
      lineWidth: 2,
      lineColor: "#d63031",
      fillColor: "#fff",
    },
  };

  Highcharts.chart("chartContainer", {
    chart: { backgroundColor: "#fcfcfc" },
    title: { text: "" },
    xAxis: {
      categories: dateList,
      title: { text: "Date" },
    },
    yAxis: {
      title: { text: "Power Consumption (Watts)" },
    },
    credits: {
      enabled: false,
    },
    tooltip: {
      shared: true,
      valueSuffix: " W",
    },
    plotOptions: {
      column: {
        borderRadius: 5,
        pointPadding: 0.1,
      },
    },
    series: [...machineSeries, averageLine],
  });

  const donutData = machineSeries.map((series, i) => ({
    name: series.name,
    y: series.data.reduce((a, b) => a + b, 0),
    color: gradients[i % gradients.length],
  }));

  Highcharts.chart("donutContainer", {
    chart: {
      type: "pie",
      backgroundColor: "#fcfcfc",
    },
    title: { text: "" },
    tooltip: {
      pointFormat: "{series.name}: <b>{point.y} W</b>",
    },
    credits: {
      enabled: false,
    },
    plotOptions: {
      pie: {
        innerSize: "70%",
        dataLabels: {
          enabled: true,
          format: "{point.name}<br>{point.y} W",
          style: { fontSize: "12px" },
        },
      },
    },
    series: [
      {
        name: "Total",
        data: donutData,
      },
    ],
  });
}

document.addEventListener("DOMContentLoaded", function () {
  const filterBtn = document.getElementById("filterBtn");
  filterBtn.addEventListener("click", loadChart);
});

$(document).ready(function () {
  $("#machine").select2({
    placeholder: "Select Machine(s)",
    width: "resolve",
  });
});
