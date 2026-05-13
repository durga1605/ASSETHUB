function getCSRFToken() {
  return document.querySelector("[name=csrfmiddlewaretoken]").value;
}

document.addEventListener("DOMContentLoaded", function () {
  const locationWrapper = document.getElementById("locationWrapper");

  // ➕ ADD & ❌ REMOVE LOCATION ROW
  locationWrapper.addEventListener("click", function (e) {
    if (e.target.closest(".add-location")) {
      const row = document.createElement("div");
      row.className = "input-group mb-2 location-row";
      row.innerHTML = `
                <input type="text"
                       name="location_name[]"
                       class="form-control"
                       placeholder="ENTER LOCATION NAME"
                       autocomplete="off"
                       required>

                <button type="button"
                        class="btn btn-sm btn-danger remove-location">
                    <i class="fas fa-times"></i>
                </button>
            `;
      locationWrapper.appendChild(row);
    }

    if (e.target.closest(".remove-location")) {
      e.target.closest(".location-row").remove();
    }
  });

  // 🔠 FORCE UPPERCASE (ALL LOCATION INPUTS)
  document.addEventListener("input", function (e) {
    if (e.target.name === "location_name[]") {
      e.target.value = e.target.value.toUpperCase();
    }
  });

  // 🟡 SWEETALERT CONFIRMATION
  document.querySelector("form").addEventListener("submit", function (e) {
    e.preventDefault();

    Swal.fire({
      title: "Save Location?",
      text: "Do you want to save the location(s)?",
      icon: "question",
      showCancelButton: true,
      confirmButtonText: "Yes, Save",
      cancelButtonText: "Cancel",
    }).then((result) => {
      if (result.isConfirmed) {
        this.submit();
      }
    });
  });
});
$(document).ready(function () {
  // ✅ DataTable
  $("#locationTable").DataTable();

  // ✏️ EDIT LOCATION
  $(document).on("click", ".edit-location", function () {
    const row = $(this).closest("tr");
    const id = row.data("id");
    const oldName = row.find(".loc-name").text();

    Swal.fire({
      title: "Edit Location",
      input: "text",
      inputValue: oldName,
      showCancelButton: true,
      confirmButtonText: "Update",
    }).then((result) => {
      if (result.isConfirmed && result.value) {
        $.post(`/core/location/edit/${id}/`, {
          location_name: result.value,
          csrfmiddlewaretoken: getCSRFToken(),
        })
          .done(() => {
            row.find(".loc-name").text(result.value.toUpperCase());
            Swal.fire("Updated!", "Location updated", "success");
          })
          .fail((res) => {
            Swal.fire("Error", res.responseJSON.error, "error");
          });
      }
    });
  });

  // 🗑️ DELETE LOCATION
  $(document).on("click", ".delete-location", function () {
    const row = $(this).closest("tr");
    const id = row.data("id");

    Swal.fire({
      title: "Delete Location?",
      text: "This action cannot be undone",
      icon: "warning",
      showCancelButton: true,
      confirmButtonText: "Yes, Delete",
    }).then((result) => {
      if (result.isConfirmed) {
        $.post(`/core/location/delete/${id}/`, {
          csrfmiddlewaretoken: getCSRFToken(),
        }).done(() => {
          row.remove();
          Swal.fire("Deleted!", "Location removed", "success");
        });
      }
    });
  });
});
