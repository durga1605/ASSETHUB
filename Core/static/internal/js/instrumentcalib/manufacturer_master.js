function getCSRFToken() {
  return document.querySelector("[name=csrfmiddlewaretoken]").value;
}

document.addEventListener("DOMContentLoaded", function () {
  const wrapper = document.getElementById("manufacturerWrapper");

  // ==============================
  // ADD / REMOVE ROWS
  // ==============================

  wrapper.addEventListener("click", function (e) {
    // ADD ROW
    if (e.target.closest(".add-manufacturer")) {
      const row = document.createElement("div");

      row.className = "manufacturer-row border rounded p-3 mb-3";

      row.innerHTML = `

                <div class="row">
                    <div class="col-md-5">

                        <label class="fw-bold">
                            Manufacturer ID
                            <span class="text-danger">*</span>
                        </label>

                        <input
                            type="text"
                            name="manufacturer_id[]"
                            class="form-control"
                            placeholder="ENTER MANUFACTURER ID"
                            required>

                    </div>

                    <div class="col-md-5">

                        <label class="fw-bold">
                            Manufacturer Name
                            <span class="text-danger">*</span>
                        </label>

                        <input
                            type="text"
                            name="manufacturer_name[]"
                            class="form-control"
                            placeholder="ENTER MANUFACTURER NAME"
                            autocomplete="off"
                            required>

                    </div>

                    <div class="col-md-5">

                        <label class="fw-bold">
                            Remarks
                        </label>

                        <input
                            type="text"
                            name="manufacturer_remarks[]"
                            class="form-control"
                            placeholder="ENTER REMARKS">

                    </div>

                    <div class="col-md-2 d-flex align-items-end">

                        <button
                            type="button"
                            class="btn btn-sm btn-danger remove-manufacturer">

                            <i class="fas fa-times"></i>

                        </button>

                    </div>

                </div>

            `;

      wrapper.appendChild(row);
    }

    // REMOVE ROW
    if (e.target.closest(".remove-manufacturer")) {
      e.target.closest(".manufacturer-row").remove();
    }
  });

  // ==============================
  // UPPERCASE CONVERSION
  // ==============================

  document.addEventListener("input", function (e) {
    if (
      e.target.name === "manufacturer_id[]" ||
      e.target.name === "manufacturer_name[]" ||
      e.target.name === "manufacturer_remarks[]"
    ) {
      e.target.value = e.target.value.toUpperCase();
    }
  });

  // ==============================
  // SAVE CONFIRMATION
  // ==============================

  document.querySelector("form").addEventListener("submit", function (e) {
    e.preventDefault();

    Swal.fire({
      title: "Save Manufacturer?",

      text: "Do you want to save the manufacturer(s)?",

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

// =====================================
// DATATABLE
// =====================================

$(document).ready(function () {
  $("#manufacturerTable").DataTable();
});

// =====================================
// EDIT
// =====================================

$(document).on("click", ".edit-manufacturer", function () {
  const row = $(this).closest("tr");

  const id = row.data("id");
  const oldId = row.find(".manufacturer-id").text().trim();

  const oldName = row.find(".manufacturer-name").text().trim();

  const oldRemarks = row.find(".manufacturer-remarks").text().trim();

  Swal.fire({
    title: "Edit Manufacturer",

    html: `
            <input
                id="swalManufacturerId"
                class="swal2-input"
                placeholder="Manufacturer ID"
                value="${oldId}">
            <input
                id="swalManufacturerName"
                class="swal2-input"
                placeholder="Manufacturer Name"
                value="${oldName}">

            <input
                id="swalManufacturerRemarks"
                class="swal2-input"
                placeholder="Remarks"
                value="${oldRemarks}">

        `,

    focusConfirm: false,

    showCancelButton: true,

    confirmButtonText: "Update",

    preConfirm: () => {
      return {
        manufacturer_id: $("#swalManufacturerId").val(),
        manufacturer_name: $("#swalManufacturerName").val(),

        manufacturer_remarks: $("#swalManufacturerRemarks").val(),
      };
    },
  }).then((result) => {
    if (result.isConfirmed) {
      $.post(
        `/core/manufacturer/edit/${id}/`,

        {
          manufacturer_id: result.value.manufacturer_id,
          manufacturer_name: result.value.manufacturer_name,

          manufacturer_remarks: result.value.manufacturer_remarks,

          csrfmiddlewaretoken: getCSRFToken(),
        },
      )

        .done(function () {
          row
            .find(".manufacturer-id")
            .text(result.value.manufacturer_id.toUpperCase());
          row
            .find(".manufacturer-name")
            .text(result.value.manufacturer_name.toUpperCase());

          row
            .find(".manufacturer-remarks")
            .text(result.value.manufacturer_remarks.toUpperCase());

          Swal.fire(
            "Updated!",
            "Manufacturer updated successfully.",
            "success",
          );
        })

        .fail(function (res) {
          Swal.fire("Error", res.responseJSON.error, "error");
        });
    }
  });
});

// =====================================
// DELETE
// =====================================

$(document).on("click", ".delete-manufacturer", function () {
  const row = $(this).closest("tr");

  const id = row.data("id");

  Swal.fire({
    title: "Delete Manufacturer?",

    text: "This action cannot be undone.",

    icon: "warning",

    showCancelButton: true,

    confirmButtonText: "Yes, Delete",

    cancelButtonText: "Cancel",
  }).then((result) => {
    if (result.isConfirmed) {
      $.post(
        `/core/manufacturer/delete/${id}/`,

        {
          csrfmiddlewaretoken: getCSRFToken(),
        },
      )

        .done(function () {
          row.remove();

          Swal.fire(
            "Deleted!",
            "Manufacturer deleted successfully.",
            "success",
          );
        })

        .fail(function () {
          Swal.fire("Error", "Unable to delete manufacturer.", "error");
        });
    }
  });
});
