$(document).ready(function () {
  $("#dueTable").DataTable();
});
function toggleReviewForm(partId) {
  const formDiv = document.getElementById(`review-form-${partId}`);
  if (formDiv.style.display === "none") {
    formDiv.style.display = "block";
  } else {
    formDiv.style.display = "none";
  }
}
document.addEventListener("DOMContentLoaded", function () {
  document.addEventListener("input", function (e) {
    if (e.target.closest(".form-comment") && e.target.tagName === "TEXTAREA") {
      e.target.value = e.target.value.toUpperCase();
    }
  });
});

document.addEventListener("DOMContentLoaded", function () {
  const buttons = document.querySelectorAll("[id^='toggleReviewBtn_']");

  buttons.forEach(function (btn) {
    btn.addEventListener("click", function () {
      const partId = this.id.split("_")[1];
      toggleReviewForm(partId);
    });
  });

  const messageContainer = document.getElementById("fmea-review-messages");
  if (messageContainer) {
    const messages = messageContainer.querySelectorAll(".message-item");
    messages.forEach((message) => {
      const icon = message.dataset.icon || "success";
      const title = message.dataset.title || "";
      Swal.fire({
        icon: icon,
        title: title,
        timer: 1800,
        showConfirmButton: false,
        toast: true,
        position: "top-end",
      });
    });
  }
});
