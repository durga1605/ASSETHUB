const csrftoken = document.getElementById("csrfToken").value;

$(document).ready(function () {
  var plantSelect = new SlimSelect({
    select: "#plant",
    settings: {
      placeholderText: "Select Plant",
      openPosition: "down",
    },
  });

  var departmentSelect = new SlimSelect({
    select: "#department",
    settings: {
      placeholderText: "Select Department",
      openPosition: "down",
    },
  });

  var EmployeeSelect = new SlimSelect({
    select: "#newUser",
    settings: {
      placeholderText: "Select Employee",
      openPosition: "down",
    },
  });

  var departmentSelect = new SlimSelect({
    select: "#role",
    settings: {
      placeholderText: "Select role",
      openPosition: "down",
    },
  });

  $("#plant, #department").on("change", function () {
    if ($("#plant").val() !== "" && $("#department").val() !== "") {
      let plant = $("#plant").val();
      let department = $("#department").val();
      $.ajax({
        type: "POST",
        url: "/getEmployeeList/",
        headers: {
          "X-CSRFToken": csrftoken, // CSRF token from cookie
        },
        data: {
          plant_code: plant,
          dept_code: department,
        },
        success: function (response, textStatus, xhr) {
          let lvl1_list = {};
          lvl1_list = JSON.parse(xhr.responseText);
          var lvl1Selectopt = [];
          for (var key in lvl1_list) {
            if (lvl1_list.hasOwnProperty(key)) {
              lvl1Selectopt.push({
                text: `${lvl1_list[key]["name"]} (${lvl1_list[key]["code"]})`,
                value: `${lvl1_list[key]["name"]} (${lvl1_list[key]["code"]})`,
              });
            }
          }
          EmployeeSelect.setData(lvl1Selectopt);
        },
        error: function (xhr, textStatus, errorThrown) {
          EmployeeSelect.setData([]);
          if (xhr.status == 404) {
            Swal.fire({
              title: "Warning",
              text: "No Employee Found.",
              icon: "warning",
            });
          } else {
            Swal.fire({
              title: "Error",
              text: "Somthing Went Wrong.",
              icon: "error",
            });
          }
        },
      });
    }
  });
});

$(document).ready(function () {
  $("#UserCreateForm").submit(function (event) {
    event.preventDefault();

    let employeeCode = $("#newUser").val();
    let role = $("#role").val();
    let plant_code = $("#plant").val();
    let dept_code = $("#department").val();
    let employee_name = $("#newUser option:selected").text();

    if (employeeCode && role && plant_code && dept_code && employee_name) {
      $.ajax({
        url: "/createUserApi/",
        method: "POST",
        headers: {
          "X-CSRFToken": csrftoken, // CSRF token from cookie
        },
        data: {
          employeeCode: employeeCode,
          plant_code: plant_code,
          dept_code: dept_code,
          employee_name: employee_name,
          role: role,
        },
        success: function (data) {
          if (data.user_created) {
            Swal.fire({
              title: "Info",
              text: data.message,
              icon: "info",
              confirmButtonText: "OK",
            }).then(() => {
              location.reload(); // Reload after user clicks OK
            });
          } else {
            Swal.fire({
              title: "Success!",
              text: data.message,
              icon: "success",
              confirmButtonText: "OK",
            }).then(() => {
              location.reload(); // Reload after user clicks OK
            });
          }
        },
        error: function (xhr, textStatus, errorThrown) {
          Swal.fire({
            title: "Error",
            text:
              xhr.responseJSON.message ||
              "Something went wrong. Please try again.",
            icon: "error",
            confirmButtonText: "OK",
          }).then(() => {
            location.reload(); // Reload after user clicks OK
          });
        },
      });
    } else {
      Swal.fire({
        title: "Fields required",
        text: "Please fill all the required fields before submitting.",
        icon: "error",
      }).then(() => {
        location.reload(); // Reload after user clicks OK
      });
    }
  });
});
