document.addEventListener("DOMContentLoaded", function () {
  const cancelBtn = document.getElementById("cancelBtn");

  cancelBtn.addEventListener("click", function () {
    resetForm();
  });
});
$(document).ready(function () {
  $("#processtable").DataTable();

  $("#processtable").on("click", ".edit-btn", function () {
    $("#process_id").val($(this).data("id"));
    $("#process_name").val($(this).data("process_name"));
    $("#description").val($(this).data("description"));
    window.scrollTo({ top: 0, behavior: "smooth" });
  });

  $("#processtable").on("click", ".delete-btn", function () {
    let id = $(this).data("id");

    Swal.fire({
      title: "Delete this process?",
      text: "This action cannot be undone.",
      icon: "warning",
      showCancelButton: true,
      confirmButtonColor: "#d33",
    }).then((result) => {
      if (result.isConfirmed) {
        window.location.href = "/process-master/delete/" + id + "/";
      }
    });
  });
});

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
