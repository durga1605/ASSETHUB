new SlimSelect({
  select: "#instrumentSelect",
});

document
  .getElementById("instrumentSelect")
  .addEventListener("change", function () {
    let opt = this.options[this.selectedIndex];

    document.getElementById("desc").value = opt.getAttribute("data-desc") || "";
    document.getElementById("due").value = opt.getAttribute("data-due") || "";
    document.getElementById("part").value = opt.getAttribute("data-part") || "";
  });
