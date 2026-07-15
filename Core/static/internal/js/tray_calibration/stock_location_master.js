document.addEventListener("DOMContentLoaded", function () {
  var urlsEl = document.getElementById("stockLocationUrls");
  var URLS = urlsEl ? JSON.parse(urlsEl.textContent) : {};
  var csrfTokenEl = document.getElementById("csrf_token");
  var csrftoken = csrfTokenEl ? csrfTokenEl.value : getCookie("csrftoken");

  var CONFIG = {
    stock_location: {
      listUrl: URLS.stock_location_list,
      createUrl: URLS.stock_location_create,
      updateUrl: URLS.stock_location_update,
      deleteUrl: URLS.stock_location_delete,
      field: "location_name",
      label: "Location Name",
      title: "Stock Location",
      tableId: "#stockLocationTable",
      colorClass: "header-success",
    },
  };

  var currentType = "stock_location";
  var bsModal = null;

  function getModal() {
    if (!bsModal) {
      bsModal = new bootstrap.Modal(document.getElementById("masterModal"), {
        backdrop: "static",
      });
    }
    return bsModal;
  }

  function loadTable(type) {
    var cfg = CONFIG[type];
    if (!cfg) {
      return;
    }
    var $table = jQuery(cfg.tableId);
    var tbody = $table.find("tbody");

    tbody.html(
      '<tr><td colspan="3" class="text-center">' +
        '<div class="spinner-border spinner-border-sm"></div> Loading...</td></tr>',
    );

    jQuery.ajax({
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
          jQuery.each(data, function (i, row) {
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
      },
      error: function () {
        tbody.html(
          '<tr><td colspan="3" class="text-danger text-center">Error loading data.</td></tr>',
        );
      },
    });
  }

  function setModalColor(colorClass) {
    var header = document.getElementById("modalHeader");
    header.classList.remove("header-primary", "header-success");
    header.classList.add(colorClass);
  }

  function openAdd(type) {
    currentType = type;
    var cfg = CONFIG[type];
    jQuery("#modalTitle").text("Add " + cfg.title);
    jQuery("#modalLabel").text(cfg.label);
    jQuery("#modalInput").val("");
    jQuery("#editId").val("");
    setModalColor(cfg.colorClass);
    jQuery("#saveBtn")
      .removeClass("btn-warning")
      .addClass("btn-primary")
      .off("click")
      .on("click", saveRecord);
    getModal().show();
    setTimeout(function () {
      jQuery("#modalInput").focus();
    }, 400);
  }

  function editRow(type, id) {
    currentType = type;
    var cfg = CONFIG[type];
    jQuery.ajax({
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
        jQuery("#modalTitle").text("Edit " + cfg.title);
        jQuery("#modalLabel").text(cfg.label);
        jQuery("#modalInput").val(row[cfg.field]);
        jQuery("#editId").val(id);
        setModalColor(cfg.colorClass);
        jQuery("#saveBtn")
          .removeClass("btn-primary")
          .addClass("btn-warning")
          .off("click")
          .on("click", saveRecord);
        getModal().show();
        setTimeout(function () {
          jQuery("#modalInput").focus();
        }, 400);
      },
    });
  }

  function saveRecord() {
    var value = jQuery("#modalInput").val().trim();
    if (!value) {
      jQuery("#modalInput").focus();
      return;
    }

    var cfg = CONFIG[currentType];
    var isEdit = jQuery("#editId").val();
    var payload = {};
    payload[cfg.field] = value;
    if (isEdit) {
      payload.id = isEdit;
    }

    Swal.fire({
      title: isEdit ? "Update Record?" : "Create Record?",
      text:
        "Are you sure you want to " +
        (isEdit ? "update" : "create") +
        " this " +
        cfg.title.toLowerCase() +
        "?",
      icon: "question",
      showCancelButton: true,
      confirmButtonColor: "#3085d6",
      cancelButtonColor: "#d33",
      confirmButtonText: "Yes, proceed!",
      cancelButtonText: "Cancel",
    }).then(function (result) {
      if (result.isConfirmed) {
        jQuery.ajax({
          url: isEdit ? cfg.updateUrl : cfg.createUrl,
          type: "POST",
          contentType: "application/json",
          dataType: "json",
          headers: { "X-CSRFToken": csrftoken },
          data: JSON.stringify(payload),
          beforeSend: function () {
            jQuery("#saveBtn").prop("disabled", true).text("Saving...");
          },
          success: function () {
            jQuery("#saveBtn").prop("disabled", false).text("Save");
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
            jQuery("#saveBtn").prop("disabled", false).text("Save");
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

  function confirmDelete(type, id) {
    var cfg = CONFIG[type];
    Swal.fire({
      title: "Are you sure?",
      text:
        "You are about to delete this " +
        cfg.title.toLowerCase() +
        ". This action cannot be undone!",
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
    jQuery.ajax({
      url: cfg.deleteUrl,
      type: "POST",
      contentType: "application/json",
      dataType: "json",
      headers: { "X-CSRFToken": csrftoken },
      data: JSON.stringify({ id: id }),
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

  function getCookie(name) {
    var m = document.cookie.match("(^|;)\\s*" + name + "\\s*=\\s*([^;]+)");
    return m ? m.pop() : "";
  }

  jQuery("#masterModal").on("input", "#modalInput", function () {
    this.value = this.value.toUpperCase();
  });

  document
    .getElementById("masterModal")
    .addEventListener("hidden.bs.modal", function () {
      bsModal = null;
    });

  jQuery(document).on("click", ".master-add", function () {
    openAdd(jQuery(this).data("type"));
  });
  jQuery(document).on("click", ".master-edit", function () {
    editRow(jQuery(this).data("type"), jQuery(this).data("id"));
  });
  jQuery(document).on("click", ".master-delete", function () {
    confirmDelete(jQuery(this).data("type"), jQuery(this).data("id"));
  });

  loadTable("stock_location");
})(jQuery);
