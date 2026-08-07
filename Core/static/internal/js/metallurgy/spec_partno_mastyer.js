$(document).ready(function () {
  $("#partmastertable").DataTable();

  // EDIT - using event delegation for DataTable rows
  $("#partmastertable").on("click", ".edit-btn", function () {
    $("#part_id").val($(this).data("id"));
    $("#part_no").val($(this).data("part_no"));
    $("#part_name").val($(this).data("part_name"));

    $("#surface_min").val($(this).data("surface_min"));
    $("#surface_max").val($(this).data("surface_max"));
    $("#check_surface_max").prop(
      "checked",
      $(this).data("surface_max") !== "" && $(this).data("surface_max") != null,
    );
    $("#surface_max").prop("disabled", !$("#check_surface_max").is(":checked"));
    $("#core_min").val($(this).data("core_min"));
    $("#core_max").val($(this).data("core_max"));
    $("#check_core_max").prop(
      "checked",
      $(this).data("core_max") !== "" && $(this).data("core_max") != null,
    );

    $("#core_max").prop("disabled", !$("#check_core_max").is(":checked"));
    $("#ecd_min").val($(this).data("ecd_min"));
    $("#ecd_max").val($(this).data("ecd_max"));
    $("#check_ecd_max").prop(
      "checked",
      $(this).data("ecd_max") !== "" && $(this).data("ecd_max") != null,
    );

    $("#ecd_max").prop("disabled", !$("#check_ecd_max").is(":checked"));
    $("#surface_scale").val($(this).data("surface_scale"));
    $("#core_scale").val($(this).data("core_scale"));
    $("#ecd_scale").val($(this).data("ecd_scale"));
    $("#cut_off").val($(this).data("cut_off"));

    $("#case_micro").val($(this).data("case_micro"));
    $("#core_micro").val($(this).data("core_micro"));

    $("#gbo").val($(this).data("gbo"));
    $("#carbide").val($(this).data("carbide"));

    // Handle checkbox selection for edit mode
    $("#check_gbo").prop(
      "checked",
      !!($(this).data("gbo") && $(this).data("gbo").trim() !== ""),
    );
    $("#check_carbide").prop(
      "checked",
      !!($(this).data("carbide") && $(this).data("carbide").trim() !== ""),
    );

    // Update hidden input for backend compatibility
    let typeVal = "";
    if ($("#check_gbo").is(":checked") && $("#check_carbide").is(":checked"))
      typeVal = "both";
    else if ($("#check_gbo").is(":checked")) typeVal = "gbo";
    else if ($("#check_carbide").is(":checked")) typeVal = "carbide";
    $("#gbo_carbide_type_hidden").val(typeVal);

    $("#customer_name").val($(this).data("customer_name"));
    $("#customer_part_no").val($(this).data("customer_part_no"));
    $("#material_grade").val($(this).data("material_grade"));
    const partEmails = $(this).data("part_emails") || "";
    if (window.partEmailsTagify) {
      window.partEmailsTagify.value = partEmails
        .split(",")
        .map((e) => ({ value: e.trim() }))
        .filter((e) => e.value.length > 0);
    } else {
      $("#part_emails").val(partEmails);
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
  });
  $("#check_surface_max").on("change", function () {
    $("#surface_max").prop("disabled", !this.checked);

    if (!this.checked) {
      $("#surface_max").val("");
    }
  });

  $("#check_core_max").on("change", function () {
    $("#core_max").prop("disabled", !this.checked);

    if (!this.checked) {
      $("#core_max").val("");
    }
  });

  $("#check_ecd_max").on("change", function () {
    $("#ecd_max").prop("disabled", !this.checked);

    if (!this.checked) {
      $("#ecd_max").val("");
    }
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

  initPartEmailsTagify();
});

function initPartEmailsTagify() {
  const input = document.getElementById("part_emails");
  if (!input) return;

  const tagify = new Tagify(input, {
    pattern: /^[a-zA-Z0-9._%+-]+@lgb\.co\.in$/,
    dropdown: {
      enabled: 0,
    },
  });

  tagify.on("invalid", function (e) {
    Swal.fire({
      icon: "error",
      title: "Invalid Email",
      text: "Only @lgb.co.in email addresses are allowed!",
    });
  });

  window.partEmailsTagify = tagify;
}
function resetForm() {
  $("#part_id").val("");
  $("#check_gbo, #check_carbide").prop("checked", false);
  $("#gbo_carbide_type_hidden").val("");
  $("#gbo, #carbide").prop("disabled", true);
  $("#check_surface_max").prop("checked", false);
  $("#check_core_max").prop("checked", false);
  $("#check_ecd_max").prop("checked", false);

  $("#surface_max").prop("disabled", true).val("");
  $("#core_max").prop("disabled", true).val("");
  $("#ecd_max").prop("disabled", true).val("");
  if (window.partEmailsTagify) {
    window.partEmailsTagify.value = [];
  } else {
    $("#part_emails").val("");
  }
}

// Checkbox selection updates hidden input and enables/disables inputs for backend compatibility
$('input[name="is_gbo"], input[name="is_carbide"]').on("change", function () {
  let typeVal = "";
  let gbo = $("#check_gbo").is(":checked");
  let carbide = $("#check_carbide").is(":checked");

  // Enable/Disable inputs based on checkbox state
  $("#gbo").prop("disabled", !gbo);
  $("#carbide").prop("disabled", !carbide);

  if (gbo && carbide) typeVal = "both";
  else if (gbo) typeVal = "gbo";
  else if (carbide) typeVal = "carbide";

  $("#gbo_carbide_type_hidden").val(typeVal);
});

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
