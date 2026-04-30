$(document).ready(function () {
  // 🔹 DataTable
  $("#inhousetable").DataTable();

  // 🔹 Edit
  $("#inhousetable").on("click", ".edit-btn", function () {
    $("#inhouse_id").val($(this).data("id"));
    $("#inhouse_name").val($(this).data("name"));

    window.scrollTo({ top: 0, behavior: "smooth" });
  });

  // 🔹 Delete
  $("#inhousetable").on("click", ".delete-btn", function () {
    let id = $(this).data("id");

    Swal.fire({
      title: "Delete this inhouse location?",
      text: "This action cannot be undone.",
      icon: "warning",
      showCancelButton: true,
      confirmButtonColor: "#d33",
    }).then((result) => {
      if (result.isConfirmed) {
        window.location.href = "/core/inhouse-master/delete/" + id + "/";
      }
    });
  });
});

document.addEventListener("DOMContentLoaded", function () {
  const cancelBtn = document.getElementById("cancelBtn");

  cancelBtn.addEventListener("click", function () {
    resetForm();
  });
});

function resetForm() {
  $("#inhouse_id").val("");
}

$("#saveBtn").click(function () {
  var inhouseId = $("#inhouse_id").val();
  var inhouseName = $("#inhouse_name").val();

  if (!inhouseName) {
    Swal.fire({
      icon: "error",
      title: "Validation Error",
      text: "Please fill in Inhouse Location",
    });
    return;
  }

  var isEdit = inhouseId && inhouseId.trim() !== "";

  Swal.fire({
    title: isEdit ? "Update this location?" : "Save new location?",
    text: isEdit
      ? "The existing location will be updated."
      : "A new location will be added.",
    icon: "question",
    showCancelButton: true,
    confirmButtonText: "Yes, save it!",
  }).then((result) => {
    if (result.isConfirmed) {
      $("#inhouseForm").submit();
    }
  });
});
