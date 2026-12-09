document.addEventListener("DOMContentLoaded", function () {
  const verifierReports = JSON.parse(
    document.getElementById("verifier-data").textContent || "[]",
  );
  const approverReports = JSON.parse(
    document.getElementById("approver-data").textContent || "[]",
  );
  const searchableFields = [
    "report_register_no",
    "part_number",
    "part_name",
    "process",
    "received_from",
    "checked_by",
    "verified_by",
    "approved_by",
    "submitted_at",
    "status",
  ];
  let searchTerm = "";
  let verifierFilterType = null;
  let approverFilterType = null;

 const columns = [
    { title: "Sl.No", field: "id", width: 70, hozAlign: "center" },
    { title: "Date", field: "submitted_at", width: 130 },
    { title: "Report No", field: "report_register_no", width: 120 },
    { title: "Received From", field: "received_from", width: 130 },
    { title: "Part Number", field: "part_number", width: 120 },
    { title: "Part Name", field: "part_name", width: 120 },
    { title: "Process", field: "process", width: 130 },
    { title: "Checked By", field: "checked_by", width: 120 },
    { title: "Verified By", field: "verified_by", width: 120 },
    { title: "Approved By", field: "approved_by", width: 120 },
    { title: "Status", field: "status", width: 120, hozAlign: "center" },
    {
        title: "Report",
        width: 170,
        hozAlign: "center",
        formatter: (cell) => {
            let reportUrl = cell.getRow().getData().report_url;

            if (reportUrl && !reportUrl.startsWith("/core")) {
                reportUrl = "/core" + reportUrl;
            }

            return reportUrl
                ? `<a href="${reportUrl}" class="btn btn-sm btn-dark">Report</a>`
                : `<span class="text-muted">Pending</span>`;
        },
    },
];

  const savedVerifierPage = parseInt(
    localStorage.getItem("metallurgy-inspector-verifier-page"),
    10,
  );

  const verifierTable = new Tabulator("#verifierTable", {
    data: verifierReports,
    layout: "fitData",
    responsiveLayout: false,
    movableColumns: true,
    resizableColumns: true,
    pagination: "local",
    paginationSize: 10,
    paginationInitialPage: savedVerifierPage > 1 ? savedVerifierPage : 1,
    maxHeight: "500px",
    columnMinWidth: 70,
    placeholder: "No matching tickets found",
    columns: columns,
  });

  verifierTable.on("tableBuilt", function () {
    updateVerifierCount();
    setupHorizontalScroll("verifierTable");
  });
  verifierTable.on("dataLoaded", updateVerifierCount);
  verifierTable.on("dataFiltered", updateVerifierCount);
  verifierTable.on("renderComplete", updateVerifierCount);
  verifierTable.on("pageLoaded", function (page) {
    localStorage.setItem("metallurgy-inspector-verifier-page", page);
  });

  const savedApproverPage = parseInt(
    localStorage.getItem("metallurgy-inspector-approver-page"),
    10,
  );

  const approverTable = new Tabulator("#approverTable", {
    data: approverReports,
    layout: "fitColumns",
    responsiveLayout: false,
    movableColumns: true,
    resizableColumns: true,
    pagination: "local",
    paginationSize: 10,
    paginationInitialPage: savedApproverPage > 1 ? savedApproverPage : 1,
    maxHeight: "500px",
    columnMinWidth: 70,
    placeholder: "No matching tickets found",
    columns: columns,
  });

  approverTable.on("tableBuilt", function () {
    updateApproverCount();
    setupHorizontalScroll("approverTable");
  });
  approverTable.on("dataLoaded", updateApproverCount);
  approverTable.on("renderComplete", updateApproverCount);
  approverTable.on("pageLoaded", function (page) {
    localStorage.setItem("metallurgy-inspector-approver-page", page);
  });

  function updateVerifierCount() {
    const countEl = document.getElementById("verifierRecordCount");
    if (countEl) {
      countEl.innerText =
        "Total Records : " + verifierTable.getDataCount("active");
    }
  }

  function updateApproverCount() {
    const countEl = document.getElementById("approverRecordCount");
    if (countEl) {
      countEl.innerText =
        "Total Records : " + approverTable.getDataCount("active");
    }
  }

  approverTable.on("dataFiltered", updateApproverCount);

  function matchesSearch(data) {
    if (!searchTerm) return true;

    return searchableFields.some((field) =>
      String(data[field] || "")
        .toLowerCase()
        .includes(searchTerm),
    );
  }

  function applyVerifierFilters() {
    const filters = [matchesSearch];
    if (verifierFilterType === "pending_verified") {
      filters.push((data) =>
        ["SUBMITTED", "RESUBMITTED"].includes(data.status),
      );
    }

    verifierTable.setFilter((data) => filters.every((filter) => filter(data)));
    verifierTable.setPage(1);
  }

  function applyApproverFilters() {
    const filters = [matchesSearch];
    const pendingApproval =
      approverPendingActive || approverFilterType === "pending_approval";

    if (pendingApproval) {
      filters.push((data) => data.status === "VERIFIED");
    } else if (approverFilterType === "approved_reports") {
      filters.push((data) => data.status === "APPROVED");
    } else if (approverFilterType === "verified_reports") {
      filters.push((data) =>
        ["VERIFIED", "APPROVED"].includes(data.status),
      );
    }

    approverTable.setFilter((data) => filters.every((filter) => filter(data)));
    approverTable.setPage(1);
  }

  const searchInput = document.getElementById("inspectorSearch");
  const searchButton = document.getElementById("inspectorSearchButton");
  const clearSearchButton = document.getElementById("inspectorClearSearch");

  function submitInspectorSearch() {
    searchTerm = searchInput.value.trim().toLowerCase();
    applyVerifierFilters();
    applyApproverFilters();
  }

  searchButton.addEventListener("click", submitInspectorSearch);
  searchInput.addEventListener("keydown", function (event) {
    if (event.key === "Enter") {
      event.preventDefault();
      submitInspectorSearch();
    }
  });
  clearSearchButton.addEventListener("click", function () {
    searchInput.value = "";
    searchTerm = "";
    applyVerifierFilters();
    applyApproverFilters();
  });

  // Ensure count updates after full render
  setTimeout(function () {
    updateVerifierCount();
    updateApproverCount();
  }, 500);

  // Mouse wheel horizontal scroll on the table holder element
  function setupHorizontalScroll(tableId) {
    const tableHolder = document.querySelector(
      `#${tableId} .tabulator-tableholder`,
    );
    const container = tableHolder || document.querySelector("#" + tableId);

    if (container && !container.dataset.scrollSetup) {
      container.dataset.scrollSetup = "true";
      container.addEventListener(
        "wheel",
        function (e) {
          const scrollEl =
            tableHolder || this.querySelector(".tabulator-tableholder");
          if (scrollEl && scrollEl.scrollWidth > scrollEl.clientWidth) {
            e.preventDefault();
            scrollEl.scrollLeft += e.deltaY;
          }
        },
        { passive: false },
      );
    }
  }

  setupHorizontalScroll("verifierTable");
  setupHorizontalScroll("approverTable");

  // Download handlers
  document
    .getElementById("verifier-download-xlsx")
    .addEventListener("click", function () {
      verifierTable.download("xlsx", "Verifier_Tickets.xlsx", {
        sheetName: "Verifier",
      });
    });

  document
    .getElementById("verifier-download-pdf")
    .addEventListener("click", function () {
      verifierTable.download("pdf", "Verifier_Tickets.pdf", {
        orientation: "landscape",
        title: "Verifier Ticket Report",
        autoTable: {
          headStyles: { fillColor: [60, 130, 246], textColor: 255 },
          showHead: "everyPage",
        },
      });
    });

  document
    .getElementById("approver-download-xlsx")
    .addEventListener("click", function () {
      approverTable.download("xlsx", "Approver_Tickets.xlsx", {
        sheetName: "Approver",
      });
    });

  document
    .getElementById("approver-download-pdf")
    .addEventListener("click", function () {
      approverTable.download("pdf", "Approver_Tickets.pdf", {
        orientation: "landscape",
        title: "Approver Ticket Report",
        autoTable: {
          headStyles: { fillColor: [60, 130, 246], textColor: 255 },
          showHead: "everyPage",
        },
      });
    });

  const approverPendingButton = document.getElementById(
    "approver-pending-toggle",
  );
  let approverPendingActive = false;

  function applyApproverPendingFilter(active) {
    approverPendingActive = active;
    approverFilterType = null;

    if (active) {
      approverPendingButton.innerText = "Clear";
      approverPendingButton.classList.remove("btn-outline-warning");
      approverPendingButton.classList.add("btn-outline-secondary");
    } else {
      approverTable.clearFilter();
      approverPendingButton.innerText = "Pending";
      approverPendingButton.classList.remove("btn-outline-secondary");
      approverPendingButton.classList.add("btn-outline-warning");
    }
    applyApproverFilters();
  }

  if (approverPendingButton) {
    approverPendingButton.addEventListener("click", function () {
      applyApproverPendingFilter(!approverPendingActive);
    });
  }

  function applyVerifierFilter(filterType) {
    verifierFilterType = filterType === "pending_verified" ? filterType : null;
    applyVerifierFilters();
  }

  function applyApproverFilter(filterType) {
    approverPendingActive = false;
    approverFilterType = filterType;
    approverPendingButton.innerText = "Pending";
    approverPendingButton.classList.remove("btn-outline-secondary");
    approverPendingButton.classList.add("btn-outline-warning");
    applyApproverFilters();
  }

  function applyInspectorQuery() {
    const params = new URLSearchParams(window.location.search);
    const targetTab = params.get("tab");
    const targetFilter = params.get("filter");

    const verifierTab = document.getElementById("verifier-tab");
    const approverTab = document.getElementById("approver-tab");

    if (targetTab === "approver" && approverTab) {
      approverTab.click();
      if (targetFilter) {
        applyApproverFilter(targetFilter);
      }
      return;
    }

    if (targetTab === "verifier" && verifierTab) {
      verifierTab.click();
      if (targetFilter) {
        applyVerifierFilter(targetFilter);
      }
      return;
    }

    if (verifierTab && approverTab) {
      const savedTab = localStorage.getItem("inspectorActiveTab");
      if (savedTab === "approver") {
        approverTab.click();
      } else {
        verifierTab.click();
      }
    }
  }

  // Store active tab in local storage
  const verifierTab = document.getElementById("verifier-tab");
  const approverTab = document.getElementById("approver-tab");

  if (verifierTab && approverTab) {
    verifierTab.addEventListener("click", function () {
      localStorage.setItem("inspectorActiveTab", "verifier");
    });
    approverTab.addEventListener("click", function () {
      localStorage.setItem("inspectorActiveTab", "approver");
    });

    const savedTab = localStorage.getItem("inspectorActiveTab");
    if (savedTab === "approver") {
      approverTab.click();
    } else {
      verifierTab.click();
    }
  }

  applyInspectorQuery();
});
