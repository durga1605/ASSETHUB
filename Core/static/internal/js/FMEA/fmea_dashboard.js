document.addEventListener("DOMContentLoaded", function () {
  const dataScript = document.getElementById("fmea-dashboard-data");
  let fmeaData = {};
  let customerData = [];

  if (dataScript) {
    try {
      fmeaData = JSON.parse(dataScript.textContent || "{}");
    } catch (error) {
      console.error("Invalid FMEA dashboard JSON data", error);
      fmeaData = {};
    }
  }

  const customerDataScript = document.getElementById("fmea-customer-data");
  if (customerDataScript) {
    try {
      customerData = JSON.parse(customerDataScript.textContent || "[]");
    } catch (error) {
      console.error("Invalid customer data JSON", error);
      customerData = [];
    }
  }

  const total = Number(fmeaData.total || 0);
  const dueSoon = Number(fmeaData.dueSoon || 0);
  const overdue = Number(fmeaData.overdue || 0);
  const completed = Number(fmeaData.completed || 0);
  const scheduled = Number(fmeaData.scheduled || 0);
  const completedUrl = fmeaData.completedUrl || "#";

  const palette = {
    total: "#DB2B39",
    dueSoon: "#29335C",
    overdue: "#F3A712",
    completed: "#534D41",
    scheduled: "#eed89dff",
  };

  const donutColors = [
    "#29335C",
    "#DB2B39",
    "#F3A712",
    "#534D41",
    "#9876e7",
    "#030a0f",
    "#0c4222",
    "#6e1b43",
  ];

  const customerColorMap = {};
  customerData.forEach((c, i) => {
    customerColorMap[c.customer] = donutColors[i % donutColors.length];
  });

  const table = $("#fmeatable").DataTable({
    pageLength: 10,
    ordering: true,
    order: [[5, "asc"]],
    columnDefs: [{ orderable: false, targets: -1 }],
  });

  function populateCustomerFilter() {
    const customerSet = new Set();

    table.rows().every(function () {
      const data = this.data();
      const customer = (data[2] || "").replace(/<[^>]*>/g, "").trim();
      if (customer) customerSet.add(customer);
    });

    const customerFilter = $("#customerFilter");
    customerFilter.empty();
    customerFilter.append('<option value="">All Customers</option>');

    [...customerSet].sort().forEach((c) => {
      customerFilter.append(`<option value="${c}">${c}</option>`);
    });
  }

  populateCustomerFilter();

  table.on("draw", function () {
    populateCustomerFilter();
  });

  $("#recordCount").text("Total Records: " + table.rows().count());

  function extractDMY(dateStr) {
    if (!dateStr) return null;
    dateStr = dateStr.replace(/<[^>]*>/g, "").trim();
    const m = dateStr.match(/(\d{1,2})-(\d{1,2})-(\d{4})/);
    if (!m) return null;
    return new Date(m[3], m[2] - 1, m[1]);
  }

  $.fn.dataTable.ext.search.push(function (settings, data) {
    if (settings.nTable.id !== "fmeatable") return true;

    const start = $("#startDate").val();
    const end = $("#endDate").val();
    const monthFilter = $("#monthFilter").val();
    const yearFilter = $("#yearFilter").val();
    const statusFilter = $("#statusFilter").val();
    const customerFilter = $("#customerFilter").val();

    const customerText = (data[2] || "").toLowerCase();
    const statusText = (data[7] || "").toLowerCase();
    const nextReview = extractDMY(data[5]);

    if (!nextReview) return false;
    if (start) {
      const s = new Date(start);
      s.setHours(0, 0, 0, 0);
      if (nextReview < s) return false;
    }
    if (end) {
      const e = new Date(end);
      e.setHours(23, 59, 59, 999);
      if (nextReview > e) return false;
    }
    if (monthFilter !== "") {
      if (nextReview.getMonth() !== parseInt(monthFilter, 10)) return false;
    }
    if (yearFilter) {
      if (nextReview.getFullYear() !== parseInt(yearFilter, 10)) return false;
    }
    if (statusFilter) {
      const normalizedStatus = statusText.replace(/\s+/g, "");
      const normalizedFilter = statusFilter.replace(/\s+/g, "");
      if (!normalizedStatus.includes(normalizedFilter)) return false;
    }
    if (customerFilter) {
      if (!customerText.includes(customerFilter.toLowerCase())) return false;
    }
    return true;
  });

  $("#filterBtn").click(function () {
    table.draw();
    $("#recordCount").text(
      "Total Records: " + table.rows({ search: "applied" }).count(),
    );
  });

  $("#clearBtn").click(function () {
    $("#startDate, #endDate").val("");
    $("#monthFilter, #yearFilter").val("");
    $("#statusFilter, #customerFilter").val("");
    table.draw();
    $("#recordCount").text("Total Records: " + table.rows().count());
  });

  table.on("draw", function () {
    $("#recordCount").text(
      "Total Records: " + table.rows({ search: "applied" }).count(),
    );
  });

  let customerPieChartRef = null;

  Highcharts.chart("statusBarChart", {
    chart: { type: "column" },
    title: {
      text: "Review Status",
      style: { fontWeight: "700", fontSize: "18px" },
    },
    credits: { enabled: false },
    legend: { enabled: false },
    xAxis: {
      type: "category",
      labels: { style: { fontWeight: "700", fontSize: "14px" } },
    },
    yAxis: {
      title: { text: "Count", style: { fontWeight: "700", fontSize: "15px" } },
      allowDecimals: false,
      labels: { style: { fontWeight: "700", fontSize: "13px" } },
    },
    accessibility: { enabled: false },
    plotOptions: {
      series: {
        cursor: "pointer",
        dataLabels: {
          enabled: true,
          format: "{point.y}",
          style: { fontWeight: "700", fontSize: "13px", textOutline: "none" },
        },
      },
    },
    series: [
      {
        name: "Status",
        data: [
          { name: "Total", y: total, color: palette.total, customStatus: "" },
          {
            name: "Due Soon",
            y: dueSoon,
            color: palette.dueSoon,
            customStatus: "due soon",
          },
          {
            name: "Overdue",
            y: overdue,
            color: palette.overdue,
            customStatus: "overdue",
          },
          {
            name: "Scheduled",
            y: scheduled,
            color: palette.scheduled,
            customStatus: "scheduled",
          },
          {
            name: "Completed",
            y: completed,
            color: palette.completed,
            customStatus: "completed",
          },
        ],
        point: {
          events: {
            click: function () {
              if (this.customStatus === "completed") {
                window.location.href = completedUrl;
                return;
              }
              $("#statusFilter").val(this.customStatus);
              table.draw();
              $("#recordCount").text(
                "Total Records: " + table.rows({ search: "applied" }).count(),
              );
            },
          },
        },
      },
    ],
  });

  function gradient(color) {
    return {
      radialGradient: { cx: 0.5, cy: 0.3, r: 0.7 },
      stops: [
        [0, Highcharts.color(color).brighten(0.2).get("rgb")],
        [1, Highcharts.color(color).brighten(-0.2).get("rgb")],
      ],
    };
  }

  customerPieChartRef = Highcharts.chart("statusDoughnut", {
    chart: { type: "pie", style: { fontWeight: "bold" } },
    title: { text: "Customer Distribution", style: { fontWeight: "bold" } },
    credits: { enabled: false },
    tooltip: {
      useHTML: true,
      style: { fontWeight: "bold" },
      pointFormat:
        '<span style="font-weight:bold"><b>{point.y}</b> Parts ({point.percentage:.1f}%)</span>',
    },
    legend: { itemStyle: { fontWeight: "bold" } },
    plotOptions: {
      pie: {
        size: "85%",
        allowPointSelect: true,
        cursor: "pointer",
        borderWidth: 1,
        dataLabels: {
          enabled: true,
          useHTML: true,
          format:
            '<span style="font-weight:bold"><b>{point.name}</b><br>{point.y} Parts<br>{point.percentage:.1f}%</span>',
          distance: 30,
          style: { fontWeight: "bold", fontSize: "0.9rem" },
        },
        point: {
          events: {
            click: function () {
              $("#customerFilter").val(this.name);
              table.draw();
              $("#recordCount").text(
                "Total Records: " + table.rows({ search: "applied" }).count(),
              );
            },
          },
        },
      },
    },
    accessibility: { enabled: false },
    series: [
      {
        name: "Customers",
        colorByPoint: false,
        data: customerData.map((c) => ({
          name: c.customer,
          y: c.count,
          color: gradient(customerColorMap[c.customer]),
        })),
      },
    ],
  });

  $("#customerFilterToggle").on("click", function () {
    $("#customerFilterBox").toggle();
  });

  $("#applyCustomerFilter").on("click", function () {
    const selected = $("#customerSelect").val();
    if (!selected || selected.length === 0) return;
    const filteredData = customerData
      .filter((c) => selected.includes(c.customer))
      .map((c) => ({
        name: c.customer,
        y: c.count,
        color: gradient(customerColorMap[c.customer]),
      }));

    if (
      customerPieChartRef &&
      customerPieChartRef.series &&
      customerPieChartRef.series[0]
    ) {
      customerPieChartRef.series[0].setData(filteredData, true);
    }

    $("#customerFilterBox").hide();
  });

  function loadStatusChart(data) {
    if (!data || !data.categories || !data.values) return;
    Highcharts.chart("statusBarChart", {
      chart: { type: "column" },
      title: { text: null },
      xAxis: { categories: data.categories },
      yAxis: { title: { text: "Count" }, allowDecimals: false },
      credits: { enabled: false },
      accessibility: { enabled: false },
      series: [{ name: "Reviews", data: data.values }],
    });
  }
});
