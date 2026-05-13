function getCSRFToken() {
  return document.querySelector("[name=csrfmiddlewaretoken]").value;
}

$(document).ready(function () {
  // ✅ FIXED: Store DataTable reference
  const table = $("#masterTable").DataTable();

  // ✅ SAVE CONFIRM
  $("#masterForm").on("submit", function (e) {
    e.preventDefault();

    Swal.fire({
      title: "Save Instrument?",
      icon: "question",
      showCancelButton: true,
      confirmButtonText: "Yes, Save",
    }).then((result) => {
      if (result.isConfirmed) {
        this.submit();
      }
    });
  });

  // ✏️ EDIT - COMPLETELY FIXED
  $(document).on("click", ".edit-master", function () {
    const row = $(this).closest("tr");
    const id = row.data("id");
    const instrumentIdCell = row.find(".instrument-id"); // Direct DOM selector
    const oldVal = instrumentIdCell.text().trim();

    Swal.fire({
      title: "Edit Instrument ID",
      input: "text",
      inputValue: oldVal,
      inputAttributes: {
        autocapitalize: "characters",
      },
      showCancelButton: true,
      confirmButtonText: "Update",
    }).then((result) => {
      if (result.isConfirmed && result.value.trim()) {
        const newVal = result.value.toUpperCase().trim();

        // ✅ GET CSRF TOKEN
        const csrfToken = $("[name=csrfmiddlewaretoken]").val();

        $.ajaxSetup({
          beforeSend: function (xhr, settings) {
            if (
              !/^(GET|HEAD|OPTIONS|TRACE)$/i.test(settings.type) &&
              !this.crossDomain
            ) {
              xhr.setRequestHeader("X-CSRFToken", csrfToken);
            }
          },
        });

        $.post(`/core/instrument-master/edit/${id}/`, {
          instrument_id: newVal,
        })
          .done((response) => {
            // ✅ Update DOM cell
            instrumentIdCell.text(newVal);

            // ✅ Force DataTables redraw
            table.row(row).invalidate().draw(false);

            Swal.fire(
              "Updated!",
              "Instrument ID updated successfully",
              "success",
            );
          })
          .fail((xhr) => {
            console.error("Edit error:", xhr.responseText);
            let errorMsg = "Update failed";

            if (xhr.responseJSON && xhr.responseJSON.error) {
              errorMsg = xhr.responseJSON.error;
            } else if (xhr.status === 403) {
              errorMsg = "Permission denied";
            } else if (xhr.status === 404) {
              errorMsg = "Instrument not found";
            }

            Swal.fire("Error", errorMsg, "error");
          });
      }
    });
  });

  // 🗑 DELETE - FIXED
  $(document).on("click", ".delete-master", function () {
    const row = $(this).closest("tr");
    const id = row.data("id");

    Swal.fire({
      title: "Delete Instrument?",
      text: "This action cannot be undone",
      icon: "warning",
      showCancelButton: true,
      confirmButtonText: "Yes, Delete",
    }).then((result) => {
      if (result.isConfirmed) {
        const csrfToken = $("[name=csrfmiddlewaretoken]").val();

        $.ajaxSetup({
          beforeSend: function (xhr, settings) {
            if (
              !/^(GET|HEAD|OPTIONS|TRACE)$/i.test(settings.type) &&
              !this.crossDomain
            ) {
              xhr.setRequestHeader("X-CSRFToken", csrfToken);
            }
          },
        });

        $.post(`/core/instrument-master/delete/${id}/`, {})
          .done(() => {
            // ✅ Use DataTables proper removal
            table.row(row).remove().draw();
            Swal.fire("Deleted!", "Instrument removed", "success");
          })
          .fail((xhr) => {
            console.error("Delete error:", xhr.responseText);
            Swal.fire("Error", "Delete failed", "error");
          });
      }
    });
  });

  // 🔠 FORCE UPPERCASE INPUT
  $("input[name='instrument_id']").on("input", function () {
    this.value = this.value.toUpperCase();
  });
});
