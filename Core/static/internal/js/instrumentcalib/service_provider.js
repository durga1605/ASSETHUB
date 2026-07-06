function getCSRFToken() {
  return document.querySelector("[name=csrfmiddlewaretoken]").value;
}

document.addEventListener("DOMContentLoaded", function () {
  const wrapper = document.getElementById("serviceProviderWrapper");

  // =====================================
  // ADD / REMOVE ROW
  // =====================================

  wrapper.addEventListener("click", function (e) {
    // ADD ROW
    if (e.target.closest(".add-service-provider")) {
      const row = document.createElement("div");

      row.className = "service-provider-row border rounded p-3 mb-3";

      row.innerHTML = `

                <div class="row">
                    <div class="col-md-3">

                        <label class="fw-bold">
                            Service Provider ID
                            <span class="text-danger">*</span>
                        </label>

                        <input
                            type="text"
                            name="service_provider_id[]"
                            class="form-control"
                            placeholder="ENTER SERVICE PROVIDER ID"
                            required>

                    </div>
                    <div class="col-md-5">

                        <label class="fw-bold">
                            Service Provider Name
                            <span class="text-danger">*</span>
                        </label>

                        <input
                            type="text"
                            name="service_provider_name[]"
                            class="form-control"
                            placeholder="ENTER SERVICE PROVIDER NAME"
                            autocomplete="off"
                            required>

                    </div>

                    <div class="col-md-5">

                        <label class="fw-bold">
                            Remarks
                        </label>

                        <input
                            type="text"
                            name="service_provider_remarks[]"
                            class="form-control"
                            placeholder="ENTER REMARKS">

                    </div>

                    <div class="col-md-2 d-flex align-items-end">

                        <button
                            type="button"
                            class="btn btn-danger remove-service-provider w-100">

                            <i class="fas fa-times"></i>

                        </button>

                    </div>

                </div>

            `;

      wrapper.appendChild(row);
    }

    // REMOVE ROW
    if (e.target.closest(".remove-service-provider")) {
      e.target.closest(".service-provider-row").remove();
    }
  });

  // =====================================
  // UPPERCASE
  // =====================================

  document.addEventListener("input", function (e) {
    if (
      e.target.name === "service_provider_id[]" ||
      e.target.name === "service_provider_name[]" ||
      e.target.name === "service_provider_remarks[]"
    ) {
      e.target.value = e.target.value.toUpperCase();
    }
  });

  // =====================================
  // SAVE CONFIRMATION
  // =====================================

  document.querySelector("form").addEventListener("submit", function (e) {
    e.preventDefault();

    Swal.fire({
      title: "Save Service Provider?",
      text: "Do you want to save the service provider(s)?",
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
  $("#serviceProviderTable").DataTable();
});

// =====================================
// EDIT
// =====================================

$(document).on("click", ".edit-service-provider", function () {
  const row = $(this).closest("tr");

  const id = row.data("id");
  const oldId = row.find(".service-provider-id").text().trim();
  const oldName = row.find(".service-provider-name").text().trim();
  const oldRemarks = row.find(".service-provider-remarks").text().trim();

  Swal.fire({
    title: "Edit Service Provider",

    html: `
            <input
              id="serviceProviderId"
              class="swal2-input"
              placeholder="Service Provider ID"
              value="${oldId}">

            <input
                id="serviceProviderName"
                class="swal2-input"
                placeholder="Service Provider Name"
                value="${oldName}">

            <input
                id="serviceProviderRemarks"
                class="swal2-input"
                placeholder="Remarks"
                value="${oldRemarks}">

        `,

    showCancelButton: true,

    confirmButtonText: "Update",

    focusConfirm: false,

    preConfirm: () => {
      const providerId = $("#serviceProviderId").val().trim();
      const providerName = $("#serviceProviderName").val().trim();

      const providerRemarks = $("#serviceProviderRemarks").val().trim();
      if (!providerId) {
        Swal.showValidationMessage("Service Provider ID is required.");
        return false;
      }
      if (!providerName) {
        Swal.showValidationMessage("Service Provider Name is required.");

        return false;
      }

      return {
        service_provider_id: providerId,
        service_provider_name: providerName,

        service_provider_remarks: providerRemarks,
      };
    },
  }).then((result) => {
    if (!result.isConfirmed) return;

    $.post(
      `/core/service-provider/edit/${id}/`,

      {
        service_provider_id: result.value.service_provider_id,
        service_provider_name: result.value.service_provider_name,

        service_provider_remarks: result.value.service_provider_remarks,

        csrfmiddlewaretoken: getCSRFToken(),
      },
    )

      .done(function () {
        row
          .find(".service-provider-id")
          .text(result.value.service_provider_id.toUpperCase());
        row
          .find(".service-provider-name")
          .text(result.value.service_provider_name.toUpperCase());

        row
          .find(".service-provider-remarks")
          .text(result.value.service_provider_remarks.toUpperCase());

        Swal.fire(
          "Updated!",
          "Service Provider updated successfully.",
          "success",
        );
      })

      .fail(function (xhr) {
        Swal.fire("Error", xhr.responseJSON.error, "error");
      });
  });
});

// =====================================
// DELETE
// =====================================

$(document).on("click", ".delete-service-provider", function () {
  const row = $(this).closest("tr");

  const id = row.data("id");

  Swal.fire({
    title: "Delete Service Provider?",

    text: "This action cannot be undone.",

    icon: "warning",

    showCancelButton: true,

    confirmButtonText: "Yes, Delete",

    cancelButtonText: "Cancel",
  }).then((result) => {
    if (!result.isConfirmed) return;

    $.post(
      `/core/service-provider/delete/${id}/`,

      {
        csrfmiddlewaretoken: getCSRFToken(),
      },
    )

      .done(function () {
        row.remove();

        Swal.fire(
          "Deleted!",
          "Service Provider deleted successfully.",
          "success",
        );
      })

      .fail(function () {
        Swal.fire("Error", "Unable to delete Service Provider.", "error");
      });
  });
});
