let removedDocs = [];

function getCSRFToken() {
  return document.querySelector("[name=csrfmiddlewaretoken]").value;
}

function showSavingLoader(title, text) {
  Swal.fire({
    title: title,
    text: text,
    allowOutsideClick: false,
    allowEscapeKey: false,
    showConfirmButton: false,
    didOpen: () => {
      Swal.showLoading();
    },
  });
}

$(document).ready(function () {
  $("#typeTable").DataTable();

  // Save Confirm
  $("#typeForm").on("submit", function (e) {
    e.preventDefault();

    const form = this;

    Swal.fire({
      title: "Save Machine Type?",
      icon: "question",
      showCancelButton: true,
      confirmButtonText: "Yes",
    }).then((result) => {
      if (!result.isConfirmed) {
        return;
      }

      const formData = new FormData(form);
      const saveBtn = $(form).find('button[type="submit"]');

      saveBtn.prop("disabled", true);
      showSavingLoader(
        "Saving Machine Type",
        "Uploading documents. Please wait.",
      );

      $.ajax({
        url: window.location.pathname,
        type: "POST",
        data: formData,
        processData: false,
        contentType: false,

        success: function (res) {
          saveBtn.prop("disabled", false);
          if (res.ok) {
            const count = $("#typeTable tbody tr").length + 1;

            $("#typeTable tbody").append(`
                        <tr data-id="${res.id}">
                            <td>${count}</td>
                            <td class="type-name">
                                ${res.name}
                            </td>
                            <td>
                                <a href="/core/machine-type-documents/view/${res.id}/" target="_blank" class="btn btn-sm btn-info">
                                    View
                                </a>
                            </td>
                            <td class="text-center">
                                <button class="btn btn-sm btn-primary edit-type">
                                    Edit
                                </button>

                                <button class="btn btn-sm btn-danger delete-type">
                                    Delete
                                </button>
                            </td>
                        </tr>
                    `);

            form.reset();

            Swal.fire("Saved", res.message, "success");
          } else {
            Swal.fire("Error", res.message, "error");
          }
        },

        error: function (xhr) {
          saveBtn.prop("disabled", false);
          const msg = xhr.responseJSON?.message || "Error saving machine type.";

          Swal.fire("Error", msg, "error");
        },
      });
    });
  });

  // EDIT
  $(document).on("click", ".edit-type", function () {
    removedDocs = []; // Reset removed documents list

    const row = $(this).closest("tr");
    const id = row.data("id");
    const oldVal = row.find(".type-name").text().trim();

    Swal.fire({
      title: "Edit Machine Type",
      html: `
            <div class="mb-3 text-start">
                <label class="form-label">Machine Type Name</label>
                <input
                    id="swal_machine_type"
                    class="swal2-input"
                    value="${oldVal}">
            </div>

            <div id="existing_docs_container" class="mb-3 text-start">
                <label class="form-label">Existing Documents</label>
                <div id="existing_docs_list" class="list-group">
                    <p class="text-muted mb-0">Loading documents...</p>
                </div>
            </div>

            <div class="mb-3 text-start">
                <label class="form-label">
                    Add More Documents (Optional)
                </label>

                <input
                    type="file"
                    id="swal_document"
                    class="form-control"
                    multiple>
            </div>
        `,
      showCancelButton: true,
      confirmButtonText: "Update",
      width: "600px",

      didOpen: () => {
        $.get(`/core/machine-type-documents/api/${id}/`, function (data) {
          const container = $("#existing_docs_list");
          container.empty();

          if (data.documents && data.documents.length > 0) {
            data.documents.forEach(function (doc) {
              container.append(`
                            <div class="list-group-item d-flex justify-content-between align-items-center">
                                <a href="${doc.url}" target="_blank" class="text-decoration-none">
                                    <i class="bi bi-file-earmark-text me-2"></i>${doc.file_name}
                                </a>

                                <button
                                    type="button"
                                    class="btn btn-sm btn-danger remove-doc-btn"
                                    data-id="${doc.id}">
                                    <i class="bi bi-x-lg"></i>
                                </button>
                            </div>
                        `);
            });
          } else {
            container.append(
              '<p class="text-muted mb-0">No documents found.</p>',
            );
          }
        }).fail(function () {
          $("#existing_docs_list").html(
            '<p class="text-danger mb-0">Error loading documents.</p>',
          );
        });
      },

      preConfirm: () => {
        const name = document.getElementById("swal_machine_type").value.trim();

        const files = document.getElementById("swal_document").files;

        if (!name) {
          Swal.showValidationMessage("Machine Type Name is required");
          return false;
        }

        return {
          name: name,
          files: files,
          deleteDocIds: removedDocs,
        };
      },
    }).then((result) => {
      if (!result.isConfirmed) {
        return;
      }

      const formData = new FormData();

      formData.append("name", result.value.name);
      formData.append("csrfmiddlewaretoken", getCSRFToken());

      // New files only
      for (let i = 0; i < result.value.files.length; i++) {
        formData.append("document", result.value.files[i]);
      }

      // Only removed docs
      result.value.deleteDocIds.forEach((docId) => {
        formData.append("delete_doc_ids", docId);
      });

      showSavingLoader(
        "Updating Machine Type",
        "Uploading documents. Please wait.",
      );

      $.ajax({
        url: `/core/machine-type-master/edit/${id}/`,
        type: "POST",
        data: formData,
        processData: false,
        contentType: false,

        success: function (res) {
          if (res.ok) {
            row.find(".type-name").text(res.name);

            Swal.fire("Updated", res.message, "success");

            setTimeout(() => {
              location.reload();
            }, 1000);
          } else {
            Swal.fire("Error", res.message, "error");
          }
        },

        error: function (xhr) {
          const msg = xhr.responseJSON?.message || "Update failed.";

          Swal.fire("Error", msg, "error");
        },
      });
    });
  });
  // DELETE
  $(document).on("click", ".delete-type", function () {
    const row = $(this).closest("tr");
    const id = row.data("id");

    Swal.fire({
      title: "Delete Machine Type?",
      icon: "warning",
      showCancelButton: true,
      confirmButtonText: "Yes, Delete",
    }).then((res) => {
      if (res.isConfirmed) {
        $.post(`/core/machine-type-master/delete/${id}/`, {
          csrfmiddlewaretoken: getCSRFToken(),
        })
          .done(function (data) {
            if (data.ok) {
              row.remove();
              Swal.fire("Deleted", "Removed.", "success");
            } else {
              Swal.fire("Error", data.message, "error");
            }
          })
          .fail(function (xhr) {
            const msg = xhr.responseJSON
              ? xhr.responseJSON.message
              : "Delete failed.";
            Swal.fire("Error", msg, "error");
          });
      }
    });
  });
  $(document).on("click", ".remove-doc-btn", function () {
    const docId = $(this).data("id");

    if (!removedDocs.includes(docId)) {
      removedDocs.push(docId);
    }

    $(this).closest(".list-group-item").remove();

    if ($("#existing_docs_list .list-group-item").length === 0) {
      $("#existing_docs_list").html(
        '<p class="text-muted mb-0">No documents found.</p>',
      );
    }
  });
});
