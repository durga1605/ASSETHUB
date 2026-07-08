(function (jQ) {
  "use strict";

  /* ─── URLs injected from template via data-urls attribute ─── */
  var urlsEl = document.getElementById("trayMasterUrls");
  var URLS = urlsEl ? JSON.parse(urlsEl.textContent) : {};
  var csrfTokenEl = document.getElementById("csrf_token");
  var csrftoken = csrfTokenEl ? csrfTokenEl.value : getCookie("csrftoken");
  var CONFIG = {
    tray_type: {
      listUrl: URLS.tray_type_list,
      createUrl: URLS.tray_type_create,
      updateUrl: URLS.tray_type_update,
      deleteUrl: URLS.tray_type_delete,
      field: "tray_type",
      label: "Tray Type Name",
      title: "Tray Type Master",
      tableId: "#trayTypeTable",
      colorClass: "header-primary",
    },
    tray_location: {
      listUrl: URLS.tray_location_list,
      createUrl: URLS.tray_location_create,
      updateUrl: URLS.tray_location_update,
      deleteUrl: URLS.tray_location_delete,
      field: "location_name",
      label: "Location Name",
      title: "Tray Location Master",
      tableId: "#trayLocationTable",
      colorClass: "header-success",
    },
    tray_cleaned_by: {
      listUrl: URLS.tray_cleaned_by_list,
      createUrl: URLS.tray_cleaned_by_create,
      updateUrl: URLS.tray_cleaned_by_update,
      deleteUrl: URLS.tray_cleaned_by_delete,
      field: "name",
      label: "Name",
      title: "Calibrated By Master",
      tableId: "#trayCleanedByTable",
      colorClass: "header-info",
    },
    tray_status: {
      listUrl: URLS.tray_status_list,
      createUrl: URLS.tray_status_create,
      updateUrl: URLS.tray_status_update,
      deleteUrl: URLS.tray_status_delete,
      field: "status_name",
      label: "Status Name",
      title: "Status Master",
      tableId: "#trayStatusTable",
      colorClass: "header-warning",
    },
  };

  var TAB_TYPE_MAP = {
    "tray-type-tab": "tray_type",
    "tray-location-tab": "tray_location",
    "tray-cleaned-by-tab": "tray_cleaned_by",
    "tray-status-tab": "tray_status",
  };

  var currentType = "tray_type";
  var bsModal = null; /* Bootstrap 5 Modal instance */

  function getModal() {
    if (!bsModal) {
      bsModal = new bootstrap.Modal(document.getElementById("masterModal"), {
        backdrop: "static",
      });
    }
    return bsModal;
  }

  /* ─── Tab Switch (native BS5 event — jQuery delegation breaks after layout reloads jQuery) ─── */
  function bindTabEvents() {
    document
      .querySelectorAll('#trayMasterTabs button[data-bs-toggle="pill"]')
      .forEach(function (tabEl) {
        tabEl.addEventListener("shown.bs.tab", function () {
          currentType = TAB_TYPE_MAP[tabEl.id];
          if (currentType) {
            loadTable(currentType);
          }
        });
      });
  }

  /* ─── Load Table ─── */
  function loadTable(type) {
    var cfg = CONFIG[type];
    if (!cfg) {
      return;
    }
    var $table = jQ(cfg.tableId);
    var tbody = $table.find("tbody");

    tbody.html(
      '<tr><td colspan="3" class="text-center">' +
        '<div class="spinner-border spinner-border-sm"></div> Loading...</td></tr>',
    );

    jQ.ajax({
      url: cfg.listUrl,
      type: "GET",
      dataType: "json",
      success: function (data) {
        tbody.empty();
        if (!Array.isArray(data) || data.length === 0) {
          tbody.append(
            '<tr><td colspan="3" class="text-center text-muted">No records found.</td></tr>',
          );
        } else {
          jQ.each(data, function (i, row) {
            tbody.append(
              "<tr>" +
                '<td class="text-center">' +
                (i + 1) +
                "</td>" +
                "<td>" +
                (row[cfg.field] || "") +
                "</td>" +
                '<td class="text-center">' +
                '<div class="action-buttons">' +
                '<button class="btn btn-outline-primary btn-sm master-edit"' +
                ' data-type="' +
                type +
                '" data-id="' +
                row.id +
                '">' +
                '<i class="fas fa-pen"></i></button> ' +
                '<button class="btn btn-outline-danger btn-sm master-delete"' +
                ' data-type="' +
                type +
                '" data-id="' +
                row.id +
                '">' +
                '<i class="fas fa-trash"></i></button>' +
                "</div></td></tr>",
            );
          });
        }
        // No DataTables; keep the table simple and stable.
      },
      error: function (xhr) {
        tbody.html(
          '<tr><td colspan="3" class="text-danger text-center">Error loading data.</td></tr>',
        );
      },
    });
  }
  /* ─── Set modal header colour via CSS class (no inline style → CSP safe) ─── */
  function setModalColor(colorClass) {
    var header = document.getElementById("modalHeader");
    header.classList.remove("header-primary", "header-success");
    header.classList.add(colorClass);
  }

  /* ─── Open Add Modal ─── */
  function openAdd(type) {
    currentType = type;
    var cfg = CONFIG[type];
    jQ("#modalTitle").text("Add " + cfg.title);
    jQ("#modalLabel").text(cfg.label);
    jQ("#modalInput").val("");
    jQ("#editId").val("");
    setModalColor(cfg.colorClass);
    jQ("#saveBtn")
      .removeClass("btn-warning")
      .addClass("btn-primary")
      .off("click")
      .on("click", saveRecord);
    getModal().show();
    setTimeout(function () {
      jQ("#modalInput").focus();
    }, 400);
  }

  /* ─── Open Edit Modal ─── */
  function editRow(type, id) {
    currentType = type;
    var cfg = CONFIG[type];
    jQ.ajax({
      url: cfg.listUrl,
      type: "GET",
      dataType: "json",
      cache: false,
      success: function (data) {
        var row = data.find(function (d) {
          return d.id === id;
        });
        if (!row) {
          Swal.fire("Not Found", "The record was not found.", "error");
          return;
        }
        jQ("#modalTitle").text("Edit " + cfg.title);
        jQ("#modalLabel").text(cfg.label);
        jQ("#modalInput").val(row[cfg.field]);
        jQ("#editId").val(id);
        setModalColor(cfg.colorClass);
        jQ("#saveBtn")
          .removeClass("btn-primary")
          .addClass("btn-warning")
          .off("click")
          .on("click", saveRecord);
        getModal().show();
        setTimeout(function () {
          jQ("#modalInput").focus();
        }, 400);
      },
    });
  }

  /* ─── Save (Create / Update) ─── */
  function saveRecord() {
    var value = jQ("#modalInput").val().trim();
    if (!value) {
      jQ("#modalInput").focus();
      return;
    }

    var cfg = CONFIG[currentType];
    var isEdit = jQ("#editId").val();
    var payload = {};
    payload[cfg.field] = value;
    if (isEdit) {
      payload.id = isEdit;
    }

    Swal.fire({
      title: isEdit ? "Update Record?" : "Create Record?",
      text: `Are you sure you want to ${isEdit ? "update" : "create"} this ${cfg.title.toLowerCase()}?`,
      icon: "question",
      showCancelButton: true,
      confirmButtonColor: "#3085d6",
      cancelButtonColor: "#d33",
      confirmButtonText: "Yes, proceed!",
      cancelButtonText: "Cancel",
    }).then((result) => {
      if (result.isConfirmed) {
        jQ.ajax({
          url: isEdit ? cfg.updateUrl : cfg.createUrl,
          type: "POST",
          contentType: "application/json",
          dataType: "json",
          headers: { "X-CSRFToken": csrftoken },
          data: JSON.stringify(payload),
          beforeSend: function () {
            jQ("#saveBtn").prop("disabled", true).text("Saving...");
          },
          success: function () {
            jQ("#saveBtn").prop("disabled", false).text("Save");
            getModal().hide();
            loadTable(currentType);
            Swal.fire({
              icon: "success",
              title: "Success!",
              text: isEdit ? "Record updated." : "Record created.",
              timer: 2000,
              showConfirmButton: false,
            });
          },
          error: function (xhr) {
            jQ("#saveBtn").prop("disabled", false).text("Save");
            var msg = "Operation failed. Please try again.";
            try {
              var err = JSON.parse(xhr.responseText);
              msg = err.detail || msg;
            } catch (e) {}
            Swal.fire({
              icon: "error",
              title: "Oops!",
              text: msg,
              timer: 2500,
              showConfirmButton: false,
            });
          },
        });
      }
    });
  }

  /* ─── Delete ─── */
  function confirmDelete(type, id) {
    var cfg = CONFIG[type];
    Swal.fire({
      title: "Are you sure?",
      text: `You are about to delete this ${cfg.title.toLowerCase()}. This action cannot be undone!`,
      icon: "warning",
      showCancelButton: true,
      confirmButtonColor: "#d33",
      cancelButtonColor: "#3085d6",
      confirmButtonText: "Yes, delete it!",
      cancelButtonText: "Cancel",
    }).then(function (result) {
      if (result.value) {
        doDelete(type, id);
      }
    });
  }

  function doDelete(type, id) {
    var cfg = CONFIG[type];
    jQ.ajax({
      url: cfg.deleteUrl,
      type: "POST",
      contentType: "application/json",
      dataType: "json",
      headers: { "X-CSRFToken": csrftoken },
      data: JSON.stringify({ id: id }),
      beforeSend: function () {
        // Optional: show loading state
      },
      success: function () {
        loadTable(type);
        Swal.fire({
          icon: "success",
          title: "Deleted!",
          text: "Record removed.",
          timer: 2000,
          showConfirmButton: false,
        });
      },
      error: function () {
        Swal.fire({
          icon: "error",
          title: "Oops!",
          text: "Delete failed.",
          timer: 2500,
          showConfirmButton: false,
        });
      },
    });
  }

  /* ─── CSRF ─── */
  function getCookie(name) {
    var m = document.cookie.match("(^|;)\\s*" + name + "\\s*=\\s*([^;]+)");
    return m ? m.pop() : "";
  }

  /* ─── Auto uppercase ─── */
  jQ("#masterModal").on("input", "#modalInput", function () {
    this.value = this.value.toUpperCase();
  });

  /* ─── Reset bsModal on hidden (so it can re-init after DOM changes) ─── */
  document
    .getElementById("masterModal")
    .addEventListener("hidden.bs.modal", function () {
      bsModal = null;
    });

  /* ─── Event delegation ─── */
  jQ(document).on("click", ".master-add", function () {
    openAdd(jQ(this).data("type"));
  });
  jQ(document).on("click", ".master-edit", function () {
    editRow(jQ(this).data("type"), jQ(this).data("id"));
  });
  jQ(document).on("click", ".master-delete", function () {
    confirmDelete(jQ(this).data("type"), jQ(this).data("id"));
  });

  /* ─── Init (after layout scripts: jQuery, Bootstrap, DataTables) ─── */
  bindTabEvents();
  loadTable("tray_type");
})(jQuery);
