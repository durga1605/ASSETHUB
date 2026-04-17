document.addEventListener("DOMContentLoaded", function () {
  const plantSelect = document.getElementById("plant_select");
  const divisionBox = document.getElementById("division_box");

  function toggleDivision() {
    if (plantSelect.value === "123") {
      divisionBox.style.display = "block";
    } else {
      divisionBox.style.display = "none";
    }
  }

  plantSelect.addEventListener("change", toggleDivision);

  // Run on page load
  toggleDivision();
});
