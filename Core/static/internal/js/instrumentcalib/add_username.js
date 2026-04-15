document.addEventListener("click", function (e) {
  if (e.target.closest(".add-username")) {
    const wrapper = document.getElementById("usernameWrapper");

    const row = document.createElement("div");
    row.className = "input-group mb-2 username-row";
    row.innerHTML = `
            <input type="text" name="username[]" class="form-control" placeholder="ENTER USERNAME" required>
            <button type="button" class="btn btn-sm btn-danger remove-username">
                <i class="fas fa-minus"></i>
            </button>
        `;
    wrapper.appendChild(row);
  }

  if (e.target.closest(".remove-username")) {
    e.target.closest(".username-row").remove();
  }
});
document
  .getElementById("usernameForm")
  .addEventListener("submit", function (e) {
    e.preventDefault(); // stop normal submit

    const inputs = document.querySelectorAll('input[name="username[]"]');
    let hasValue = false;

    inputs.forEach((input) => {
      if (input.value.trim() !== "") {
        hasValue = true;
      }
    });

    if (!hasValue) {
      Swal.fire({
        icon: "warning",
        title: "No Username",
        text: "Please enter at least one username.",
      });
      return;
    }

    Swal.fire({
      title: "Save Username(s)?",
      text: "Do you want to save the entered username(s)?",
      icon: "question",
      showCancelButton: true,
      confirmButtonText: "Yes, Save",
      cancelButtonText: "Cancel",
      confirmButtonColor: "#0d6efd",
      cancelButtonColor: "#6c757d",
    }).then((result) => {
      if (result.isConfirmed) {
        e.target.submit(); // submit form
      }
    });
  });
$(document).ready(function () {
  $("#usernameTable").DataTable();

  // ✏️ EDIT USERNAME
  $(document).on("click", ".edit-username", function () {
    const row = $(this).closest("tr");
    const id = row.data("id");
    const oldName = row.find(".username-text").text();

    Swal.fire({
      title: "Edit Username",
      input: "text",
      inputValue: oldName,
      showCancelButton: true,
      confirmButtonText: "Update",
    }).then((result) => {
      if (result.isConfirmed && result.value) {
        $.post(`/username/edit/${id}/`, {
          username: result.value,
          csrfmiddlewaretoken: "{{ csrf_token }}",
        })
          .done(() => {
            row.find(".username-text").text(result.value);
            Swal.fire("Updated!", "Username updated", "success");
          })
          .fail((res) => {
            Swal.fire("Error", res.responseJSON.error, "error");
          });
      }
    });
  });

  const row = $(this).closest("tr");
  const id = row.data("id");

  Swal.fire({
    title: "Delete Username?",
    text: "This action cannot be undone",
    icon: "warning",
    showCancelButton: true,
    confirmButtonText: "Yes, Delete",
  }).then((result) => {
    if (result.isConfirmed) {
      $.post(`/username/delete/${id}/`, {
        csrfmiddlewaretoken: "{{ csrf_token }}",
      }).done(() => {
        row.remove();
        Swal.fire("Deleted!", "Username removed", "success");
      });
    }
  });

  if (e.target.closest(".add-username")) {
    const wrapper = document.getElementById("usernameWrapper");

    const row = document.createElement("div");
    row.className = "input-group mb-2 username-row";
    row.innerHTML = `
            <input type="text" name="username[]" class="form-control" placeholder="ENTER USERNAME" required>
            <button type="button" class="btn btn-sm btn-danger remove-username">
                <i class="fas fa-minus"></i>
            </button>
        `;
    wrapper.appendChild(row);
  }

  if (e.target.closest(".remove-username")) {
    e.target.closest(".username-row").remove();
  }
});
document
  .getElementById("usernameForm")
  .addEventListener("submit", function (e) {
    e.preventDefault(); // stop normal submit

    const inputs = document.querySelectorAll('input[name="username[]"]');
    let hasValue = false;

    inputs.forEach((input) => {
      if (input.value.trim() !== "") {
        hasValue = true;
      }
    });

    if (!hasValue) {
      Swal.fire({
        icon: "warning",
        title: "No Username",
        text: "Please enter at least one username.",
      });
      return;
    }

    Swal.fire({
      title: "Save Username(s)?",
      text: "Do you want to save the entered username(s)?",
      icon: "question",
      showCancelButton: true,
      confirmButtonText: "Yes, Save",
      cancelButtonText: "Cancel",
      confirmButtonColor: "#0d6efd",
      cancelButtonColor: "#6c757d",
    }).then((result) => {
      if (result.isConfirmed) {
        e.target.submit(); // submit form
      }
    });
  });
$(document).ready(function () {
  $("#usernameTable").DataTable();

  // ✏️ EDIT USERNAME
  $(document).on("click", ".edit-username", function () {
    const row = $(this).closest("tr");
    const id = row.data("id");
    const oldName = row.find(".username-text").text();

    Swal.fire({
      title: "Edit Username",
      input: "text",
      inputValue: oldName,
      showCancelButton: true,
      confirmButtonText: "Update",
    }).then((result) => {
      if (result.isConfirmed && result.value) {
        $.post(`/username/edit/${id}/`, {
          username: result.value,
          csrfmiddlewaretoken: "{{ csrf_token }}",
        })
          .done(() => {
            row.find(".username-text").text(result.value);
            Swal.fire("Updated!", "Username updated", "success");
          })
          .fail((res) => {
            Swal.fire("Error", res.responseJSON.error, "error");
          });
      }
    });
  });

  // 🗑️ DELETE USERNAME
  $(document).on("click", ".delete-username", function () {
    const row = $(this).closest("tr");
    const id = row.data("id");

    Swal.fire({
      title: "Delete Username?",
      text: "This action cannot be undone",
      icon: "warning",
      showCancelButton: true,
      confirmButtonText: "Yes, Delete",
    }).then((result) => {
      if (result.isConfirmed) {
        $.post(`/username/delete/${id}/`, {
          csrfmiddlewaretoken: "{{ csrf_token }}",
        }).done(() => {
          row.remove();
          Swal.fire("Deleted!", "Username removed", "success");
        });
      }
    });
  });
});
