$(document).ready(function () {
  $("#vendortable").DataTable();

  $("#vendortable").on("click", ".edit-btn", function () {
    $("#vendor_id").val($(this).data("id"));
    $("#vendor_name").val($(this).data("vendor_name"));
    $("#vendor_details").val($(this).data("vendor_details"));
    window.scrollTo({ top: 0, behavior: "smooth" });
  });

  $("#vendortable").on("click", ".delete-btn", function () {
    let id = $(this).data("id");

    Swal.fire({
      title: "Delete this vendor?",
      text: "This action cannot be undone.",
      icon: "warning",
      showCancelButton: true,
      confirmButtonColor: "#d33",
    }).then((result) => {
      if (result.isConfirmed) {
        window.location.href = "/core/vendor-master/delete/" + id + "/";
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
  $("#vendor_id").val("");
}

$("#saveBtn").click(function () {
  var vendorId = $("#vendor_id").val();
  var vendorName = $("#vendor_name").val();

  if (!vendorName) {
    Swal.fire({
      icon: "error",
      title: "Validation Error",
      text: "Please fill in Vendor Name",
    });
    return;
  }

  var isEdit = vendorId && vendorId.trim() !== "";
  var confirmTitle = isEdit ? "Update this vendor?" : "Save this new vendor?";
  var confirmText = isEdit
    ? "The existing vendor details will be updated."
    : "A new vendor will be added to the master.";

  Swal.fire({
    title: confirmTitle,
    text: confirmText,
    icon: "question",
    showCancelButton: true,
    confirmButtonText: "Yes, save it!",
    cancelButtonText: "Cancel",
  }).then((result) => {
    if (result.isConfirmed) {
      $("#vendorForm").submit();
    }
  });
});
