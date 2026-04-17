document.addEventListener("DOMContentLoaded", function () {
  const buttons = document.querySelectorAll(".doc-btn");

  buttons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.dataset.target;

      // Close all lists
      document
        .querySelectorAll(".doc-list-wrapper")
        .forEach((l) => (l.style.display = "none"));

      // Remove active state
      buttons.forEach((b) => b.classList.remove("active"));

      // Open the selected list
      const list = document.getElementById(target);
      if (list) {
        list.style.display = "block";
      }

      btn.classList.add("active");
    });
  });
});
