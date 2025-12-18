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
