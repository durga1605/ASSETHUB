function getCSRFToken() {
  return document.querySelector("[name=csrfmiddlewaretoken]").value;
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
      if (result.isConfirmed) {
        $.post(window.location.pathname, $(form).serialize())
          .done(function (res) {
            if (res.ok) {
              const count = $("#typeTable tbody tr").length + 1;
              $("#typeTable tbody").append(
                `<tr data-id="${res.id}">
                  <td>${count}</td>
                  <td class="type-name">${res.name}</td>
                  <td class="text-center">
                    <button class="btn btn-sm btn-primary edit-type">Edit</button>
                    <button class="btn btn-sm btn-danger delete-type">Delete</button>
                  </td>
                </tr>`,
              );
              form.reset();
              Swal.fire("Saved", res.message, "success");
            } else {
              Swal.fire("Error", res.message, "error");
            }
          })
          .fail(function (xhr) {
            const msg = xhr.responseJSON
              ? xhr.responseJSON.message
              : "Error saving.";
            Swal.fire("Error", msg, "error");
          });
      }
    });
  });

  // EDIT
  $(document).on("click", ".edit-type", function () {
    const row = $(this).closest("tr");
    const id = row.data("id");
    const oldVal = row.find(".type-name").text();

    Swal.fire({
      title: "Edit Machine Type",
      input: "text",
      inputValue: oldVal,
      showCancelButton: true,
      confirmButtonText: "Update",
    }).then((result) => {
      if (result.isConfirmed && result.value) {
        $.post(`/core/machine-type-master/edit/${id}/`, {
          name: result.value,
          csrfmiddlewaretoken: getCSRFToken(),
        })
          .done(function (res) {
            if (res.ok) {
              row.find(".type-name").text(res.name);
              Swal.fire("Updated", "Machine type updated.", "success");
            } else {
              Swal.fire("Error", res.message, "error");
            }
          })
          .fail(function (xhr) {
            const msg = xhr.responseJSON
              ? xhr.responseJSON.message
              : "Update failed.";
            Swal.fire("Error", msg, "error");
          });
      }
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
});
