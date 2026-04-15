$(document).ready(function () {
  $(".moduleTable").DataTable({
    pageLength: 10,
  });
});
document.addEventListener("DOMContentLoaded", function () {
  // 🔹 Activate stored tab on load
  const activeTab = localStorage.getItem("activeMailTab");

  if (activeTab) {
    const triggerEl = document.querySelector(`a[href="${activeTab}"]`);
    if (triggerEl) {
      new bootstrap.Tab(triggerEl).show();
    }
  }

  // 🔹 Store tab when clicked
  const tabLinks = document.querySelectorAll('a[data-bs-toggle="tab"]');

  tabLinks.forEach(function (tab) {
    tab.addEventListener("shown.bs.tab", function (event) {
      localStorage.setItem("activeMailTab", event.target.getAttribute("href"));
    });
  });
});
