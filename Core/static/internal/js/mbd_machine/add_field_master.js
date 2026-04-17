function getCSRFToken() {
  return document.querySelector("[name=csrfmiddlewaretoken]").value;
}

$(document).ready(function () {
  $("#fieldTable").DataTable();

  // Save Confirm
  $("#fieldForm").on("submit", function (e) {
    e.preventDefault();
    Swal.fire({
      title: "Save Field?",
      icon: "question",
      showCancelButton: true,
      confirmButtonText: "Yes",
    }).then((result) => {
      if (result.isConfirmed) {
        this.submit();
      }
    });
  });

  // EDIT
  $(document).on("click", ".edit-field", function () {
    const row = $(this).closest("tr");
    const id = row.data("id");
    const oldVal = row.find(".field-name").text();

    Swal.fire({
      title: "Edit Field Name",
      input: "text",
      inputValue: oldVal,
      showCancelButton: true,
      confirmButtonText: "Update",
    }).then((result) => {
      if (result.isConfirmed && result.value) {
        $.post(`/machine-field-master/edit/${id}/`, {
          field_name: result.value,
          csrfmiddlewaretoken: getCSRFToken(),
        }).done(() => {
          row.find(".field-name").text(result.value.toUpperCase());
          Swal.fire("Updated", "Field updated", "success");
        });
      }
    });
  });

  // DELETE
  $(document).on("click", ".delete-field", function () {
    const row = $(this).closest("tr");
    const id = row.data("id");

    Swal.fire({
      title: "Delete?",
      icon: "warning",
      showCancelButton: true,
      confirmButtonText: "Yes",
    }).then((res) => {
      if (res.isConfirmed) {
        $.post(`/machine-field-master/delete/${id}/`, {
          csrfmiddlewaretoken: getCSRFToken(),
        }).done(() => {
          row.remove();
          Swal.fire("Deleted", "Removed", "success");
        });
      }
    });
  });
});
