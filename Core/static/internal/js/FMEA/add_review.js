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
