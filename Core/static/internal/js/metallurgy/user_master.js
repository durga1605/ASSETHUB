$(document).ready(function () {
  $("#usertable").DataTable();

  $("#employee_no, #employee_name").on("input", function () {
    this.value = this.value.toUpperCase();
  });

  $("#usertable").on("click", ".edit-btn", function () {
    $("#user_id").val($(this).data("id"));
    $("#employee_no").val($(this).data("employee_no"));
    $("#employee_name").val($(this).data("employee_name"));
    $("#is_active").prop(
      "checked",
      String($(this).data("is_active")) === "true",
    );
    window.scrollTo({ top: 0, behavior: "smooth" });
  });

  $("#usertable").on("click", ".delete-btn", function () {
    const deleteUrl = $(this).data("delete-url");
    Swal.fire({
      title: "Delete this approval user?",
      text: "This action cannot be undone.",
      icon: "warning",
      showCancelButton: true,
      confirmButtonColor: "#d33",
      confirmButtonText: "Delete",
      cancelButtonText: "Cancel",
    }).then((result) => {
      if (result.isConfirmed) {
        window.location.href = deleteUrl;
      }
    });
  });
});

document.addEventListener("DOMContentLoaded", function () {
  const cancelBtn = document.getElementById("cancelBtn");
  if (!cancelBtn) return;
  cancelBtn.addEventListener("click", function () {
    resetUserMasterForm();
  });
});

function resetUserMasterForm() {
  $("#user_id").val("");
  $("#is_active").prop("checked", true);
}

$("#saveBtn").click(function () {
  const userId = $("#user_id").val();
  const employeeNo = $("#employee_no").val().trim().toUpperCase();
  const employeeName = $("#employee_name").val().trim().toUpperCase();
  $("#employee_no").val(employeeNo);
  $("#employee_name").val(employeeName);

  if (!employeeNo || !employeeName) {
    Swal.fire({
      icon: "error",
      title: "Validation Error",
      text: "Please fill Employee No and Employee Name.",
    });
    return;
  }

  const isEdit = userId && userId.trim() !== "";
  Swal.fire({
    title: isEdit ? "Update this user?" : "Save this new user?",
    text: isEdit
      ? "Existing approval user details will be updated."
      : "New approval user will be added to master.",
    icon: "question",
    showCancelButton: true,
    confirmButtonText: "Yes, save it!",
    cancelButtonText: "Cancel",
  }).then((result) => {
    if (result.isConfirmed) {
      $("#userMasterForm").submit();
    }
  });
});
