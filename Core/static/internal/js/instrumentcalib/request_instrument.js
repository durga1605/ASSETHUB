$(document).ready(function () {
  $("#requestTable").DataTable({
    pageLength: 10,
    ordering: true,
  });

  // ✅ Set today's date (reliable)
  let today = new Date().toISOString().split("T")[0];
  $("#todayDate").val(today);

  // ✅ Safe event binding
  let instrumentSelect = document.getElementById("instrumentSelect");
  if (instrumentSelect) {
    instrumentSelect.addEventListener("change", function () {
      let desc = this.options[this.selectedIndex].getAttribute("data-desc");
      document.getElementById("desc").innerText = desc || "";
    });
  }
});

// 🔄 Toggle Inhouse / Vendor
$("input[name='request_type']").change(function () {
  let value = $(this).val();

  if (value === "INHOUSE") {
    $("#locationDiv").removeClass("d-none");

    $("#vendorDiv").addClass("d-none");
    $("#vendorPersonDiv").addClass("d-none");
  } else {
    $("#locationDiv").addClass("d-none");

    $("#vendorDiv").removeClass("d-none");
    $("#vendorPersonDiv").removeClass("d-none");
  }
});
