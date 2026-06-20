$(document).ready(function () {
  $("#partmastertable").DataTable();

  // EDIT - using event delegation for DataTable rows
  $("#partmastertable").on("click", ".edit-btn", function () {
    $("#part_id").val($(this).data("id"));
    $("#part_no").val($(this).data("part_no"));
    $("#part_name").val($(this).data("part_name"));

    $("#surface_min").val($(this).data("surface_min"));
    $("#surface_max").val($(this).data("surface_max"));

    $("#core_min").val($(this).data("core_min"));
    $("#core_max").val($(this).data("core_max"));

    $("#ecd_min").val($(this).data("ecd_min"));
    $("#ecd_max").val($(this).data("ecd_max"));

    $("#surface_scale").val($(this).data("surface_scale"));
    $("#core_scale").val($(this).data("core_scale"));
    $("#ecd_scale").val($(this).data("ecd_scale"));
    $("#cut_off").val($(this).data("cut_off"));

    $("#case_micro").val($(this).data("case_micro"));
    $("#core_micro").val($(this).data("core_micro"));

    $("#gbo").val($(this).data("gbo"));
    $("#carbide").val($(this).data("carbide"));
    $("#customer_name").val($(this).data("customer_name"));
    $("#customer_part_no").val($(this).data("customer_part_no"));
    $("#material_grade").val($(this).data("material_grade"));
    window.scrollTo({ top: 0, behavior: "smooth" });
  });

  // DELETE - using event delegation for DataTable rows
  $("#partmastertable").on("click", ".delete-btn", function () {
    let id = $(this).data("id");

    Swal.fire({
      title: "Delete this part?",
      text: "This action cannot be undone.",
      icon: "warning",
      showCancelButton: true,
      confirmButtonColor: "#d33",
    }).then((result) => {
      if (result.isConfirmed) {
        window.location.href = "/core/part-master/delete/" + id + "/";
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
  $("#part_id").val("");
}

$("#saveBtn").click(function () {
  var partId = $("#part_id").val();
  var partNo = $("#part_no").val();
  var partName = $("#part_name").val();

  if (!partNo || !partName) {
    Swal.fire({
      icon: "error",
      title: "Validation Error",
      text: "Please fill in Part No and Part Name",
    });
    return;
  }

  var surfaceMin = parseFloat($("#surface_min").val());
  var surfaceMax = parseFloat($("#surface_max").val());
  var coreMin = parseFloat($("#core_min").val());
  var coreMax = parseFloat($("#core_max").val());
  var ecdMin = parseFloat($("#ecd_min").val());
  var ecdMax = parseFloat($("#ecd_max").val());

  if (!isNaN(surfaceMin) && !isNaN(surfaceMax) && surfaceMin > surfaceMax) {
    Swal.fire({
      icon: "error",
      title: "Validation Error",
      text: "Surface Min cannot be greater than Surface Max",
    });
    return;
  }

  if (!isNaN(coreMin) && !isNaN(coreMax) && coreMin > coreMax) {
    Swal.fire({
      icon: "error",
      title: "Validation Error",
      text: "Core Min cannot be greater than Core Max",
    });
    return;
  }

  if (!isNaN(ecdMin) && !isNaN(ecdMax) && ecdMin > ecdMax) {
    Swal.fire({
      icon: "error",
      title: "Validation Error",
      text: "ECD Min cannot be greater than ECD Max",
    });
    return;
  }

  var isEdit = partId && partId.trim() !== "";
  var confirmTitle = isEdit ? "Update this part?" : "Save this new part?";
  var confirmText = isEdit
    ? "The existing part details will be updated."
    : "A new part will be added to the master.";

  Swal.fire({
    title: confirmTitle,
    text: confirmText,
    icon: "question",
    showCancelButton: true,
    confirmButtonText: "Yes, save it!",
    cancelButtonText: "Cancel",
  }).then((result) => {
    if (result.isConfirmed) {
      $("#partForm").submit();
    }
  });
});

document.getElementById("image").addEventListener("change", function () {
  const file = this.files[0];

  if (!file) return;

  const reader = new FileReader();

  reader.onload = function (e) {
    const preview = document.getElementById("imagePreview");

    preview.src = e.target.result;

    preview.classList.remove("d-none");
  };

  reader.readAsDataURL(file);
});
