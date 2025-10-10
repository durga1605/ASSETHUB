document.addEventListener("DOMContentLoaded", function () {
  const machineSelect = document.getElementById("machine");
  const filterToggleBtn = document.getElementById("filterToggleBtn");
  const filterSection = document.getElementById("filterSection");
  const rangeType = document.getElementById("rangeType");
  const filterForm = document.getElementById("filterForm");

  // Select all machines by default
  for (let i = 0; i < machineSelect.options.length; i++) {
    machineSelect.options[i].selected = true;
  }

  // Toggle Filter Section
  filterToggleBtn?.addEventListener("click", function () {
    filterSection.style.display =
      filterSection.style.display === "none" ? "block" : "none";
  });

  // Range type change
  rangeType?.addEventListener("change", handleRangeTypeChange);

  // Form submit
  filterForm?.addEventListener("submit", function (e) {
    e.preventDefault();
    loadChart();
  });

  // Load initial chart
  handleRangeTypeChange();
  loadChart(Array.from(machineSelect.options).map((opt) => opt.value));

  // Select2 initialization
  $("#machine").select2({
    placeholder: "Select Machine ID",
    width: "resolve",
  });

  // Collapse toggles
  const collapseToggles = [
    { triggerId: "calibrationCard", targetId: "calibrationCollapse" },
    { triggerId: "overdueCard", targetId: "overdueCollapse" },
    { triggerId: "serviceCard", targetId: "serviceCollapse" },
  ];

  collapseToggles.forEach(({ triggerId, targetId }) => {
    const trigger = document.getElementById(triggerId);
    const target = document.getElementById(targetId);
    if (trigger && target) {
      trigger.addEventListener("click", () => {
        const bsCollapse = new bootstrap.Collapse(target, { toggle: false });
        target.classList.contains("show")
          ? bsCollapse.hide()
          : bsCollapse.show();
      });
    }
  });
});

function handleRangeTypeChange() {
  const rangeType = document.getElementById("rangeType").value;
  const fromDateInput = document.getElementById("fromDate");
  const toDateInput = document.getElementById("toDate");
  const fromContainer = document.getElementById("fromDateContainer");
  const toContainer = document.getElementById("toDateContainer");

  const today = new Date();
  let fromDate, toDate;

  if (rangeType === "today") {
    fromDate = toDate = today;
    fromContainer.style.display = "none";
    toContainer.style.display = "none";
  } else if (rangeType === "weekly") {
    fromDate = new Date(today);
    fromDate.setDate(today.getDate() - 6);
    toDate = today;
    fromContainer.style.display = "none";
    toContainer.style.display = "none";
  } else if (rangeType === "monthly") {
    fromDate = new Date(today.getFullYear(), today.getMonth(), 1);
    toDate = today;
    fromContainer.style.display = "none";
    toContainer.style.display = "none";
  } else {
    fromContainer.style.display = "block";
    toContainer.style.display = "block";
    return;
  }

  fromDateInput.value = fromDate.toISOString().split("T")[0];
  toDateInput.value = toDate.toISOString().split("T")[0];
}

function loadChart(machineList = []) {
  const selectedMachines =
    machineList.length > 0
      ? machineList
      : Array.from(document.getElementById("machine").selectedOptions).map(
          (opt) => opt.value
        );

  if (selectedMachines.length === 0) {
    alert("Please select at least one machine.");
    return;
  }

  const rangeType = document.getElementById("rangeType").value;
  let fromDateStr, toDateStr;
  const today = new Date();

  if (rangeType === "today") {
    fromDateStr = toDateStr = today.toISOString().split("T")[0];
  } else if (rangeType === "weekly") {
    const weekAgo = new Date(today);
    weekAgo.setDate(today.getDate() - 6);
    fromDateStr = weekAgo.toISOString().split("T")[0];
    toDateStr = today.toISOString().split("T")[0];
  } else if (rangeType === "monthly") {
    const firstOfMonth = new Date(today.getFullYear(), today.getMonth(), 1);
    fromDateStr = firstOfMonth.toISOString().split("T")[0];
    toDateStr = today.toISOString().split("T")[0];
  } else {
    fromDateStr = document.getElementById("fromDate").value;
    toDateStr = document.getElementById("toDate").value;
  }

  const series = [
    {
      name: `Power Usage (${fromDateStr} to ${toDateStr})`,
      data: selectedMachines.map((machine) => ({
        name: machine,
        y: Math.floor(Math.random() * 100) + 100,
        color: {
          linearGradient: { x1: 0, y1: 0, x2: 0, y2: 1 },
          stops: [
            [0, "#001f3f"],
            [1, "#f9b233"],
          ],
        },
      })),
    },
  ];

  let titleSuffix = "";
  if (rangeType === "today") {
    titleSuffix = " - Today";
  } else if (rangeType === "weekly") {
    titleSuffix = " - This Week";
  } else if (rangeType === "monthly") {
    titleSuffix = " - This Month";
  } else {
    titleSuffix = ` - From ${fromDateStr} to ${toDateStr}`;
  }

  Highcharts.chart("chartContainer", {
    accessibility: { enabled: false },
    chart: { type: "column", backgroundColor: "transparent" },
    title: { text: `Power Consumption${titleSuffix}` },
    credits: { enabled: false },
    xAxis: { type: "category", title: { text: "Machine ID" } },
    yAxis: { min: 0, title: { text: "Power (Watts)" } },
    tooltip: { pointFormat: "Power: <b>{point.y} W</b>" },
    plotOptions: {
      column: {
        pointPadding: 0.2,
        borderWidth: 0,
      },
    },
    series: series,
  });
}

const collapseToggles = [
  { triggerId: "calibrationCard", targetId: "calibrationCollapse" },
  { triggerId: "overdueCard", targetId: "overdueCollapse" },
  { triggerId: "serviceCard", targetId: "serviceCollapse" },
];

collapseToggles.forEach(({ triggerId, targetId }) => {
  const trigger = document.getElementById(triggerId);
  const target = document.getElementById(targetId);
  if (trigger && target) {
    trigger.addEventListener("click", () => {
      const bsCollapse = new bootstrap.Collapse(target, { toggle: false });
      target.classList.contains("show") ? bsCollapse.hide() : bsCollapse.show();
    });
  }
});
