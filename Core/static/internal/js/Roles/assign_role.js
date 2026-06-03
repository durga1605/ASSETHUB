let availableRoles = [];
function getCSRFToken() {
  return document.querySelector("[name=csrfmiddlewaretoken]").value;
}
$(document).ready(function () {
  // Parse roles JSON from <script type="application/json" id="availableRolesData">
  try {
    const rolesScript = document.getElementById("availableRolesData");
    if (rolesScript) {
      availableRoles = JSON.parse(rolesScript.textContent);
    } else {
      availableRoles = [];
    }
  } catch (err) {
    availableRoles = [];
  }

  // Initialize Bootstrap tooltips (Bootstrap 5)
  const tooltipTriggerList = [].slice.call(
    document.querySelectorAll('[data-bs-toggle="tooltip"]'),
  );
  tooltipTriggerList.forEach((tooltipTriggerEl) => {
    new bootstrap.Tooltip(tooltipTriggerEl);
  });

  let slimSelectInstance = null;

  // Open modal and populate role select on change role button click
  $(".change-role-btn").click(function () {
    const employeeId = $(this).data("employee-id");
    const currentRoleId = $(this).data("current-role");

    $("#employeeIdInput").val(employeeId);

    const $roleSelect = $("#roleSelect");
    $roleSelect.empty();

    $.each(availableRoles, function (index, role) {
      const selected = role.role_id == currentRoleId ? "selected" : "";
      $roleSelect.append(
        `<option value="${role.role_id}" ${selected}>${role.role_name}</option>`,
      );
    });

    // Destroy previous SlimSelect instance if any
    if (slimSelectInstance) {
      slimSelectInstance.destroy();
    }

    slimSelectInstance = new SlimSelect({
      select: "#roleSelect",
    });

    // Show Bootstrap modal
    const modal = new bootstrap.Modal(
      document.getElementById("changeRoleModal"),
    );
    modal.show();
  });

  // Submit change role form via AJAX
  $("#changeRoleForm").submit(function (e) {
    e.preventDefault();

    const formData = $(this).serialize();

    $.ajax({
      url: "/core/assignrole/",
      type: "POST",
      data: formData,
      headers: {
        "X-CSRFToken": getCSRFToken(),
      },
      success: function (response) {
        if (response.success) {
          Swal.fire({
            icon: "success",
            title: "Role Changed",
            text: "The employee role has been updated successfully.",
            confirmButtonText: "OK",
          }).then(() => {
            location.reload();
          });
        } else {
          Swal.fire({
            icon: "error",
            title: "Update Failed",
            text: response.error || "Failed to update role.",
          });
        }
      },
      error: function () {
        Swal.fire({
          icon: "error",
          title: "Request Failed",
          text: "Something went wrong while updating the role.",
        });
      },
    });
  });
});

// Employee Search Filter (outside jQuery ready, since plain JS)
document
  .getElementById("employeeSearch")
  .addEventListener("input", function () {
    const filter = this.value.toLowerCase();
    const cards = document.querySelectorAll(".employee-card-item");

    cards.forEach((card) => {
      const name = card
        .querySelector(".employee-name")
        .textContent.toLowerCase();
      const code = card.innerText.toLowerCase();

      card.style.display =
        name.includes(filter) || code.includes(filter) ? "" : "none";
    });
  });
