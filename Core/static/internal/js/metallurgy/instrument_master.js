$(document).ready(function () {
  $("#instrumentTable").DataTable();

  // EDIT - using event delegation for DataTable rows
  $("#instrumentTable").on("click", ".edit-btn", function () {
    const row = $(this).closest("tr");
    const id = $(this).attr("href").split("edit_id=")[1];

    $("#instrument_id_pk").val(id);
    $("#instrument_id").val(row.find("td:eq(0)").text());
    $("#description").val(row.find("td:eq(1)").text());
    $("#make_model").val(row.find("td:eq(2)").text());

    window.scrollTo({ top: 0, behavior: "smooth" });
  });

  // DELETE - bind by form id (delegated for DataTable)
  $("#instrumentTable").on("submit", "[id^='delete-form-']", function (e) {
    e.preventDefault();
    const form = this;

    Swal.fire({
      title: "Delete Instrument?",
      text: "This action cannot be undone.",
      icon: "warning",
      showCancelButton: true,
      confirmButtonColor: "#d33",
      cancelButtonColor: "#3085d6",
      confirmButtonText: "Yes, Delete",
      cancelButtonText: "Cancel",
    }).then((result) => {
      if (result.isConfirmed) {
        form.submit();
      }
    });
  });

  $("#saveBtn").click(function () {
    const isEdit = $("#instrument_id_pk").val() !== "";

    Swal.fire({
      title: isEdit ? "Update Instrument?" : "Save Instrument?",
      icon: "question",
      showCancelButton: true,
      confirmButtonText: "Yes",
      cancelButtonText: "Cancel",
    }).then((result) => {
      if (result.isConfirmed) {
        $("#instrumentMasterForm").submit();
      }
    });
  });

  // CANCEL
  $("#cancelBtn").click(function () {
    $("#instrumentMasterForm")[0].reset();
    $("#instrument_id_pk").val("");
    $("#instrument_id").val("");
  });
});
