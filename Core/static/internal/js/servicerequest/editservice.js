document.addEventListener("DOMContentLoaded", function () {
  flatpickr("#scheduled_date", {
    enableTime: true,
    dateFormat: "Y-m-d H:i", // Date and 24-hour time
    allowInput: true,
  });

  flatpickr("#requested_date", {
    dateFormat: "Y-m-d", // Matches HTML5 'date' input format
    allowInput: true,
  });

  flatpickr("#error_date", {
    enableTime: true,
    dateFormat: "Y-m-d H:i", // Date and 24-hour time
    allowInput: true,
  });
});

$("#displayNotif").on("click", function () {
  var placementFrom = $("#notify_placement_from option:selected").val();
  var placementAlign = $("#notify_placement_align option:selected").val();
  var state = $("#notify_state option:selected").val();
  var style = $("#notify_style option:selected").val();
  var content = {};

  content.message =
    'Turning standard Bootstrap alerts into "notify" like notifications';
  content.title = "Bootstrap notify";
  if (style == "withicon") {
    content.icon = "fa fa-bell";
  } else {
    content.icon = "none";
  }
  content.url = "index.html";
  content.target = "_blank";

  $.notify(content, {
    type: state,
    placement: {
      from: placementFrom,
      align: placementAlign,
    },
    time: 1000,
    delay: 0,
  });
});

document.addEventListener("DOMContentLoaded", function () {
  const form = document.getElementById("assetForm");

  form.addEventListener("keydown", function (event) {
    if (event.key === "Enter" && event.target.tagName !== "TEXTAREA") {
      event.preventDefault(); // Prevent form submission on Enter
    }
  });
});

document.addEventListener("DOMContentLoaded", function () {
  const form = document.querySelector("form");

  form.addEventListener("submit", function (e) {
    const errorDate = new Date(document.getElementById("error_date").value);
    const requestDate = new Date(
      document.getElementById("requested_date").value
    );
    const scheduleDateInput = document.getElementById("scheduled_date"); // ✅ corrected ID
    const scheduleDateStr = scheduleDateInput.value;
    const scheduleDate = scheduleDateStr ? new Date(scheduleDateStr) : null;

    // Validation 1: Error date must be on or before requested date
    if (errorDate > requestDate) {
      alert("Error Date cannot be after Request Date.");
      e.preventDefault();
      return;
    }

    // Validation 2: Schedule date must be after requested date (if filled)
    if (scheduleDate && scheduleDate <= requestDate) {
      alert("Schedule Date must be after Request Date.");
      e.preventDefault();
      return;
    }
  });

  // Prevent accidental form submission via Enter
  form.addEventListener("keydown", function (event) {
    if (event.key === "Enter" && event.target.tagName !== "TEXTAREA") {
      event.preventDefault();
    }
  });
});
