/** Must match `path("core/", include("Core.urls"))` in Asset/urls.py */
const CORE_BASE = "/core";

function getGaugeCsrfToken() {
  const el = document.querySelector("[name=csrfmiddlewaretoken]");
  return el ? el.value : "";
}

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

  // 🟡 SWEETALERT CONFIRM + CSRF (header + body for Django)
  document.querySelector("form").addEventListener("submit", function (e) {
    e.preventDefault();

    const form = this;
    const formData = new FormData(form);

    const csrfToken = getGaugeCsrfToken();
    formData.append("csrfmiddlewaretoken", csrfToken);

    fetch(`${CORE_BASE}/gauge/check-duplicate/`, {
      method: "POST",
      body: formData,
      credentials: "same-origin",
      headers: {
        "X-Requested-With": "XMLHttpRequest",
        "X-CSRFToken": csrfToken,
      },
    })
      .then(async (res) => {
        const ct = (res.headers.get("content-type") || "").toLowerCase();
        if (!ct.includes("application/json")) {
          const text = await res.text();
          if (res.status === 403 || res.status === 401) {
            throw new Error(
              "Session expired or CSRF failed. Reload the page and try again.",
            );
          }
          throw new Error(
            text && text.length < 200
              ? `Server returned non-JSON (${res.status})`
              : `Server returned HTML instead of JSON (${res.status}). Check URL prefix matches /core/.`,
          );
        }
        const data = await res.json();
        if (!res.ok) {
          throw new Error(
            data.error || data.detail || `Request failed (${res.status})`,
          );
        }
        return data;
      })
      .then((data) => {
        if (data.duplicate) {
          Swal.fire({
            icon: "error",
            title: "Duplicate Gauge",
            text: `${data.name} already exists!`,
          });
          return;
        }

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
        Swal.fire(
          "Error",
          error && error.message ? error.message : "Please try again",
          "error",
        );
      });
  });
});

$(document).ready(function () {
  const table = $("#gaugeTable").DataTable();

  $(document).on("click", ".edit-gauge", function () {
    const row = $(this).closest("tr");
    const id = row.data("id");
    const gaugeNameCell = row.find(".gauge-name");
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

        $.post(`${CORE_BASE}/gauge/edit/${id}/`, {
          gauge_name: newName,
        })
          .done(() => {
            gaugeNameCell.text(newName);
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

        $.post(`${CORE_BASE}/gauge/delete/${id}/`, {})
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
