function getCSRFToken() {
  return document.querySelector("[name=csrfmiddlewaretoken]").value;
}

document.addEventListener("DOMContentLoaded", function () {
  const vendorWrapper = document.getElementById("vendorWrapper");

  // ➕ ADD & ❌ REMOVE VENDOR CODE ROW
  vendorWrapper.addEventListener("click", function (e) {
    if (e.target.closest(".add-vendor")) {
      const row = document.createElement("div");
      row.className = "input-group mb-2 vendor-row";
      row.innerHTML = `
                <input type="text"
                       name="vendor_code"
                       class="form-control"
                       placeholder="ENTER VENDOR CODE"
                       autocomplete="off"
                       required>

                <button type="button"
                        class="btn btn-sm btn-danger remove-vendor">
                    <i class="fas fa-times"></i>
                </button>
            `;
      vendorWrapper.appendChild(row);
    }

    if (e.target.closest(".remove-vendor")) {
      e.target.closest(".vendor-row").remove();
    }
  });

  // 🔠 FORCE UPPERCASE (VENDOR CODE INPUTS)
  document.addEventListener("input", function (e) {
    if (e.target.name === "vendor_code") {
      e.target.value = e.target.value.toUpperCase();
    }
  });

  // 🟡 SWEETALERT CONFIRMATION
  document.querySelector("form").addEventListener("submit", function (e) {
    e.preventDefault();

    Swal.fire({
      title: "Save Vendor?",
      text: "Do you want to save the vendor?",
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
  $("#vendorTable").DataTable();

  // ✏️ EDIT VENDOR
  $(document).on("click", ".edit-vendor", function () {
    const row = $(this).closest("tr");
    const id = row.data("id");
    const oldName = row.find(".vendor-name").text();

    Swal.fire({
      title: "Edit Vendor",
      input: "text",
      inputValue: oldName,
      showCancelButton: true,
      confirmButtonText: "Update",
    }).then((result) => {
      if (result.isConfirmed && result.value) {
        const newName = result.value.toUpperCase();
        $.post(`/core/vendor/edit/${id}/`, {
          vendor_name: newName,
          csrfmiddlewaretoken: getCSRFToken(),
        })
          .done(() => {
            row.find(".vendor-name").text(newName);
            Swal.fire("Updated!", "Vendor updated", "success");
          })
          .fail((res) => {
            Swal.fire("Error", res.responseJSON.error, "error");
          });
      }
    });
  });

  // 🗑️ DELETE VENDOR
  $(document).on("click", ".delete-vendor", function () {
    const row = $(this).closest("tr");
    const id = row.data("id");

    Swal.fire({
      title: "Delete Vendor?",
      text: "This action cannot be undone",
      icon: "warning",
      showCancelButton: true,
      confirmButtonText: "Yes, Delete",
    }).then((result) => {
      if (result.isConfirmed) {
        $.post(`/core/vendor/delete/${id}/`, {
          csrfmiddlewaretoken: getCSRFToken(),
        }).done(() => {
          row.remove();
          Swal.fire("Deleted!", "Vendor removed", "success");
        });
      }
    });
  });
});
