document.addEventListener("DOMContentLoaded", function () {
  var tooltipTriggerList = [].slice.call(
    document.querySelectorAll('[data-bs-toggle="tooltip"]')
  );
  tooltipTriggerList.forEach(function (tooltipTriggerEl) {
    new bootstrap.Tooltip(tooltipTriggerEl);
  });

  const deleteBtn = document.querySelector(".delete-btn");
  const csrfToken = document.getElementById("csrfToken").value;
  if (deleteBtn) {
    deleteBtn.addEventListener("click", function () {
      const deleteUrl = this.dataset.url;
      if (confirm("Are you sure you want to delete this service request?")) {
        fetch(deleteUrl, {
          method: "POST",
          headers: {
            "X-CSRFToken": csrfToken,
          },
        })
          .then((response) => {
            if (response.redirected) {
              window.location.href = response.url;
            } else {
              alert("Error deleting service request.");
            }
          })
          .catch((error) => {
            console.error("Deletion error:", error);
            alert("Something went wrong.");
          });
      }
    });
  }
});
document.addEventListener("DOMContentLoaded", function () {
  const tooltipTriggerList = [].slice.call(
    document.querySelectorAll('[data-bs-toggle="tooltip"]')
  );
  tooltipTriggerList.map(function (tooltipTriggerEl) {
    return new bootstrap.Tooltip(tooltipTriggerEl);
  });
});
