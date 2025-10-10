document.addEventListener("DOMContentLoaded", function () {
  // Flatpickr initialization
  flatpickr("#scheduled_date", {
    enableTime: true,
    dateFormat: "Y-m-d H:i",
    allowInput: true,
  });

  flatpickr("#requested_date", {
    dateFormat: "Y-m-d",
    allowInput: true,
  });

  flatpickr("#error_date", {
    enableTime: true,
    dateFormat: "Y-m-d H:i",
    allowInput: true,
  });

  // Prevent accidental Enter key submission in assetForm
  const assetForm = document.getElementById("assetForm");
  if (assetForm) {
    assetForm.addEventListener("keydown", function (event) {
      if (event.key === "Enter" && event.target.tagName !== "TEXTAREA") {
        event.preventDefault();
      }
    });
  }

  const form = document.querySelector("form");
  if (form) {
    form.addEventListener("submit", function (e) {
      const errorDate = new Date(document.getElementById("error_date").value);
      const requestDate = new Date(document.getElementById("requested_date").value);
      const scheduleDateInput = document.getElementById("scheduled_date");
      const scheduleDateStr = scheduleDateInput.value;
      const scheduleDate = scheduleDateStr ? new Date(scheduleDateStr) : null;

      // Validation 1: Error Date <= Request Date
      if (errorDate > requestDate) {
        e.preventDefault();
        Swal.fire({
          icon: "error",
          title: "Invalid Dates",
          text: "Error Date cannot be after Request Date.",
          confirmButtonColor: "#d33"
        });
        return;
      }

      // Validation 2: Schedule Date > Request Date
      if (scheduleDate && scheduleDate <= requestDate) {
        e.preventDefault();
        Swal.fire({
          icon: "error",
          title: "Invalid Schedule",
          text: "Schedule Date must be after Request Date.",
          confirmButtonColor: "#d33"
        });
        return;
      }
    });

    // Prevent accidental Enter key submission
    form.addEventListener("keydown", function (event) {
      if (event.key === "Enter" && event.target.tagName !== "TEXTAREA") {
        event.preventDefault();
      }
    });
  }
});

// Bootstrap Notify Demo
$("#displayNotif").on("click", function () {
  var placementFrom = $("#notify_placement_from option:selected").val();
  var placementAlign = $("#notify_placement_align option:selected").val();
  var state = $("#notify_state option:selected").val();
  var style = $("#notify_style option:selected").val();
  var content = {};

  content.message = 'Turning standard Bootstrap alerts into "notify" like notifications';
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
