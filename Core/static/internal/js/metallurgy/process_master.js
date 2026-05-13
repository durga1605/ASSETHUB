function processMasterDeleteUrl(processId) {
  const el = document.getElementById("process-master-config");
  if (el) {
    try {
      const cfg = JSON.parse(el.textContent);
      const tmpl = cfg.deleteUrlTemplate;
      if (tmpl) {
        return tmpl.replace(
          "00000000-0000-0000-0000-000000000001",
          String(processId),
        );
      }
    } catch (e) {
      console.warn("process-master-config parse failed", e);
    }
  }
  return "/core/process-master/delete/" + processId + "/";
}

document.addEventListener("DOMContentLoaded", function () {
  const cancelBtn = document.getElementById("cancelBtn");

  cancelBtn.addEventListener("click", function () {
    resetForm();
  });
});
$(document).ready(function () {
  $("#processtable").DataTable();

  // Edit Process
  $("#processtable").on("click", ".edit-btn", function () {
    $("#process_id").val($(this).attr("data-id"));
    $("#process_name").val($(this).attr("data-process_name"));
    $("#description").val($(this).attr("data-description"));

    window.scrollTo({
      top: 0,
      behavior: "smooth",
    });
  });

  // Delete Process
  $("#processtable").on("click", ".delete-btn", function () {
    let id = $(this).attr("data-id");

    Swal.fire({
      title: "Delete this process?",
      text: "This action cannot be undone.",
      icon: "warning",
      showCancelButton: true,
      confirmButtonColor: "#d33",
      confirmButtonText: "Yes, Delete",
    }).then((result) => {
      if (result.isConfirmed) {
        submitProcessMasterDelete(id);
      }
    });
  });
});

function submitProcessMasterDelete(processId) {
  const action = processMasterDeleteUrl(processId);
  const tokenEl = document.querySelector(
    "#processForm [name=csrfmiddlewaretoken], [name=csrfmiddlewaretoken]",
  );
  const form = document.createElement("form");
  form.method = "POST";
  form.action = action;
  if (tokenEl) {
    const hi = document.createElement("input");
    hi.type = "hidden";
    hi.name = "csrfmiddlewaretoken";
    hi.value = tokenEl.value;
    form.appendChild(hi);
  }
  document.body.appendChild(form);
  form.submit();
}

function resetForm() {
  $("#process_id").val("");
}

$("#saveBtn").click(function () {
  var processId = $("#process_id").val();
  var processName = $("#process_name").val();

  if (!processName) {
    Swal.fire({
      icon: "error",
      title: "Validation Error",
      text: "Please fill in Process Name",
    });
    return;
  }

  var isEdit = processId && processId.trim() !== "";
  var confirmTitle = isEdit ? "Update this process?" : "Save this new process?";
  var confirmText = isEdit
    ? "The existing process details will be updated."
    : "A new process will be added to the master.";

  Swal.fire({
    title: confirmTitle,
    text: confirmText,
    icon: "question",
    showCancelButton: true,
    confirmButtonText: "Yes, save it!",
    cancelButtonText: "Cancel",
  }).then((result) => {
    if (result.isConfirmed) {
      $("#processForm").submit();
    }
  });
});
