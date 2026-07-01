function scaleMasterDeleteUrl(scaleId) {
  const el = document.getElementById("scale-master-config");

  if (el) {
    try {
      const cfg = JSON.parse(el.textContent);

      return cfg.deleteUrlTemplate.replace(
        "00000000-0000-0000-0000-000000000001",
        String(scaleId),
      );
    } catch (e) {
      console.warn(e);
    }
  }

  return "/core/scale-master/delete/" + scaleId + "/";
}

document.addEventListener("DOMContentLoaded", function () {
  document.getElementById("cancelBtn").addEventListener("click", function () {
    resetScaleForm();
  });
});

$(document).ready(function () {
  $("#scaletable").DataTable();

  // Edit

  $("#scaletable").on("click", ".edit-btn", function () {
    $("#scale_id").val($(this).data("id"));

    $("#scale_name").val($(this).data("name"));

    $("#scale_type").val($(this).data("type"));

    window.scrollTo({
      top: 0,
      behavior: "smooth",
    });
  });

  // Delete

  $("#scaletable").on("click", ".delete-btn", function () {
    let id = $(this).data("id");

    Swal.fire({
      title: "Delete this scale?",
      text: "This action cannot be undone.",
      icon: "warning",
      showCancelButton: true,
      confirmButtonColor: "#d33",
      confirmButtonText: "Yes, Delete",
    }).then((result) => {
      if (result.isConfirmed) {
        submitScaleMasterDelete(id);
      }
    });
  });
});

// Delete Form

function submitScaleMasterDelete(scaleId) {
  const action = scaleMasterDeleteUrl(scaleId);

  const tokenEl = document.querySelector(
    "#scaleForm [name=csrfmiddlewaretoken], [name=csrfmiddlewaretoken]",
  );

  const form = document.createElement("form");

  form.method = "POST";

  form.action = action;

  if (tokenEl) {
    const hidden = document.createElement("input");

    hidden.type = "hidden";

    hidden.name = "csrfmiddlewaretoken";

    hidden.value = tokenEl.value;

    form.appendChild(hidden);
  }

  document.body.appendChild(form);

  form.submit();
}

// Reset

function resetScaleForm() {
  $("#scale_id").val("");

  $("#scale_name").val("");

  $("#scale_type").val("");
}

// Save / Update

$("#saveBtn").click(function () {
  let scaleId = $("#scale_id").val();

  let scaleName = $("#scale_name").val().trim();

  let scaleType = $("#scale_type").val();

  if (scaleName === "") {
    Swal.fire({
      icon: "error",
      title: "Validation Error",
      text: "Please enter Scale Name",
    });

    return;
  }

  if (scaleType === "") {
    Swal.fire({
      icon: "error",
      title: "Validation Error",
      text: "Please select Scale Type",
    });

    return;
  }

  let isEdit = scaleId !== "";

  Swal.fire({
    title: isEdit ? "Update this Scale?" : "Save this Scale?",

    text: isEdit
      ? "The existing Scale will be updated."
      : "A new Scale will be added.",

    icon: "question",

    showCancelButton: true,

    confirmButtonText: "Yes",

    cancelButtonText: "Cancel",
  }).then((result) => {
    if (result.isConfirmed) {
      $("#scaleForm").submit();
    }
  });
});
