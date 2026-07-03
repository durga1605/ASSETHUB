function getCSRFToken() {
  return document.querySelector("[name=csrfmiddlewaretoken]").value;
}

document.addEventListener("DOMContentLoaded", function () {
  const wrapper = document.getElementById("supplierWrapper");

  // ==============================
  // ADD / REMOVE SUPPLIER ROWS
  // ==============================

  wrapper.addEventListener("click", function (e) {
    // ADD
    if (e.target.closest(".add-supplier")) {
      const row = document.createElement("div");

      row.className = "supplier-row border rounded p-3 mb-3";

      row.innerHTML = `

                <div class="row">

                    <div class="col-md-5">

                        <label class="fw-bold">
                            Calibration Supplier Name
                            <span class="text-danger">*</span>
                        </label>

                        <input
                            type="text"
                            name="calibration_supplier_name[]"
                            class="form-control"
                            placeholder="ENTER CALIBRATION SUPPLIER NAME"
                            autocomplete="off"
                            required>

                    </div>

                    <div class="col-md-5">

                        <label class="fw-bold">
                            Remarks
                        </label>

                        <input
                            type="text"
                            name="calibration_supplier_remarks[]"
                            class="form-control"
                            placeholder="ENTER REMARKS">

                    </div>

                    <div class="col-md-2 d-flex align-items-end">

                        <button
                            type="button"
                            class="btn btn-danger remove-supplier w-100">

                            <i class="fas fa-times"></i>

                        </button>

                    </div>

                </div>

            `;

      wrapper.appendChild(row);
    }

    // REMOVE
    if (e.target.closest(".remove-supplier")) {
      e.target.closest(".supplier-row").remove();
    }
  });

  // ==============================
  // UPPERCASE
  // ==============================

  document.addEventListener("input", function (e) {
    if (
      e.target.name === "calibration_supplier_name[]" ||
      e.target.name === "calibration_supplier_remarks[]"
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
      title: "Save Calibration Supplier?",
      text: "Do you want to save the calibration supplier(s)?",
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

// ==============================
// DATATABLE
// ==============================

$(document).ready(function () {
  $("#supplierTable").DataTable();
});

// ==============================
// EDIT
// ==============================

$(document).on("click", ".edit-supplier", function () {
  const row = $(this).closest("tr");

  const id = row.data("id");

  const oldName = row.find(".supplier-name").text().trim();

  const oldRemarks = row.find(".supplier-remarks").text().trim();

  Swal.fire({
    title: "Edit Calibration Supplier",

    html: `

            <input
                id="supplierName"
                class="swal2-input"
                placeholder="Calibration Supplier Name"
                value="${oldName}">

            <input
                id="supplierRemarks"
                class="swal2-input"
                placeholder="Remarks"
                value="${oldRemarks}">

        `,

    showCancelButton: true,

    confirmButtonText: "Update",

    focusConfirm: false,

    preConfirm: () => {
      const supplierName = $("#supplierName").val().trim();
      const supplierRemarks = $("#supplierRemarks").val().trim();

      if (!supplierName) {
        Swal.showValidationMessage("Calibration Supplier Name is required.");

        return false;
      }

      return {
        calibration_supplier_name: supplierName,
        calibration_supplier_remarks: supplierRemarks,
      };
    },
  }).then((result) => {
    if (!result.isConfirmed) return;

    $.post(
      `/core/calibration-supplier/edit/${id}/`,

      {
        calibration_supplier_name: result.value.calibration_supplier_name,

        calibration_supplier_remarks: result.value.calibration_supplier_remarks,

        csrfmiddlewaretoken: getCSRFToken(),
      },
    )

      .done(function () {
        row
          .find(".supplier-name")
          .text(result.value.calibration_supplier_name.toUpperCase());

        row
          .find(".supplier-remarks")
          .text(result.value.calibration_supplier_remarks.toUpperCase());

        Swal.fire(
          "Updated!",
          "Calibration Supplier updated successfully.",
          "success",
        );
      })

      .fail(function (xhr) {
        Swal.fire("Error", xhr.responseJSON.error, "error");
      });
  });
});

// ==============================
// DELETE
// ==============================

$(document).on("click", ".delete-supplier", function () {
  const row = $(this).closest("tr");

  const id = row.data("id");

  Swal.fire({
    title: "Delete Calibration Supplier?",

    text: "This action cannot be undone.",

    icon: "warning",

    showCancelButton: true,

    confirmButtonText: "Yes, Delete",

    cancelButtonText: "Cancel",
  }).then((result) => {
    if (!result.isConfirmed) return;

    $.post(
      `/core/calibration-supplier/delete/${id}/`,

      {
        csrfmiddlewaretoken: getCSRFToken(),
      },
    )

      .done(function () {
        row.remove();

        Swal.fire(
          "Deleted!",
          "Calibration Supplier deleted successfully.",
          "success",
        );
      })

      .fail(function () {
        Swal.fire("Error", "Unable to delete calibration supplier.", "error");
      });
  });
});
