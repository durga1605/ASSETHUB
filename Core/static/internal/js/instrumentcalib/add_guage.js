document.addEventListener("DOMContentLoaded", function () {
  const gaugeWrapper = document.getElementById("gaugeWrapper");

  // ➕ ADD & ❌ REMOVE
  gaugeWrapper.addEventListener("click", function (e) {
    if (e.target.closest(".add-gauge")) {
      const row = document.createElement("div");
      row.className = "input-group mb-2 gauge-row";
      row.innerHTML = `
                <input type="text"
                       name="gauge_name[]"
                       class="form-control"
                       placeholder="ENTER GAUGE NAME"
                       autocomplete="off"
                       required>

                <button type="button"
                        class="btn btn-sm btn-danger remove-gauge">
                    <i class="fas fa-times"></i>
                </button>
            `;
      gaugeWrapper.appendChild(row);
    }

    if (e.target.closest(".remove-gauge")) {
      e.target.closest(".gauge-row").remove();
    }
  });

  // 🔠 FORCE UPPERCASE (ALL GAUGE INPUTS)
  document.addEventListener("input", function (e) {
    if (e.target.name === "gauge_name[]") {
      e.target.value = e.target.value.toUpperCase();
    }
  });

  // 🟡 SWEETALERT CONFIRM + FIXED CSRF
  document.querySelector("form").addEventListener("submit", function (e) {
    e.preventDefault();

    const form = this;
    const formData = new FormData(form);

    // ADD CSRF TOKEN TO FORMDATA
    const csrfToken = document.querySelector(
      "[name=csrfmiddlewaretoken]",
    ).value;
    formData.append("csrfmiddlewaretoken", csrfToken);

    // FIRST → CHECK DUPLICATE
    fetch("/gauge/check-duplicate/", {
      method: "POST",
      body: formData,
      headers: {
        "X-Requested-With": "XMLHttpRequest",
      },
    })
      .then((res) => res.json())
      .then((data) => {
        // ❌ DUPLICATE FOUND
        if (data.duplicate) {
          Swal.fire({
            icon: "error",
            title: "Duplicate Gauge",
            text: `${data.name} already exists!`,
          });
          return;
        }

        // ✅ NO DUPLICATE → ASK SAVE CONFIRM
        Swal.fire({
          title: "Save Gauge?",
          text: "Do you want to save the gauge(s)?",
          icon: "question",
          showCancelButton: true,
          confirmButtonText: "Yes, Save",
          cancelButtonText: "Cancel",
        }).then((result) => {
          if (result.isConfirmed) {
            form.submit();
          }
        });
      })
      .catch((error) => {
        console.error("Duplicate check failed:", error);
        Swal.fire("Error", "Please try again", "error");
      });
  });
});

$(document).ready(function () {
  const table = $("#gaugeTable").DataTable();

  // ✏️ EDIT GAUGE - COMPLETELY FIXED
  $(document).on("click", ".edit-gauge", function () {
    const row = $(this).closest("tr");
    const id = row.data("id");
    const gaugeNameCell = row.find(".gauge-name"); // Direct DOM selector
    const oldName = gaugeNameCell.text().trim();

    Swal.fire({
      title: "Edit Gauge",
      input: "text",
      inputValue: oldName,
      inputAttributes: {
        autocapitalize: "characters",
      },
      showCancelButton: true,
      confirmButtonText: "Update",
    }).then((result) => {
      if (result.isConfirmed && result.value.trim()) {
        const newName = result.value.toUpperCase().trim();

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

        $.post(`/gauge/edit/${id}/`, {
          gauge_name: newName,
        })
          .done((response) => {
            // Update both DOM and DataTables
            gaugeNameCell.text(newName);

            // Force DataTables to redraw this row
            table.row(row).invalidate().draw(false);

            Swal.fire("Updated!", "Gauge updated successfully", "success");
          })
          .fail((xhr) => {
            console.error("Edit error:", xhr.responseText);
            let errorMsg = "Update failed";

            if (xhr.responseJSON && xhr.responseJSON.error) {
              errorMsg = xhr.responseJSON.error;
            } else if (xhr.status === 403) {
              errorMsg = "Permission denied";
            } else if (xhr.status === 404) {
              errorMsg = "Gauge not found";
            }

            Swal.fire("Error", errorMsg, "error");
          });
      }
    });
  });

  // 🗑️ DELETE GAUGE - SINGLE FIXED VERSION (REMOVED DUPLICATE)
  $(document).on("click", ".delete-gauge", function () {
    const row = $(this).closest("tr");
    const id = row.data("id");

    Swal.fire({
      title: "Delete Gauge?",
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

        $.post(`/gauge/delete/${id}/`, {})
          .done(() => {
            table.row(row).remove().draw();
            Swal.fire("Deleted!", "Gauge removed", "success");
          })
          .fail((xhr) => {
            console.error("Delete error:", xhr.responseText);
            Swal.fire("Error", "Delete failed", "error");
          });
      }
    });
  });
});
