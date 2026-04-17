// document.addEventListener("DOMContentLoaded", function () {
//   "{% for message in messages %}";
//   Swal.fire({
//     title: "{{ message.tags|capfirst }}", // Use capfirst for better title display
//     text: "{{ message|escapejs }}",
//     icon: "{{ message.tags }}",
//     timer: 2000,
//   });
//   ("{% endfor %}");
// });

WebFont.load({
  google: { families: ["Public Sans:300,400,500,600,700"] },
  custom: {
    families: [
      "Font Awesome 5 Solid",
      "Font Awesome 5 Regular",
      "Font Awesome 5 Brands",
      "simple-line-icons",
    ],
    urls: ["{% static 'assets/css/fonts.min.css' %} "],
  },
  active: function () {
    sessionStorage.fonts = true;
  },
});
$("#lineChart").sparkline([102, 109, 120, 99, 110, 105, 115], {
  type: "line",
  height: "70",
  width: "100%",
  lineWidth: "2",
  lineColor: "#177dff",
  fillColor: "rgba(23, 125, 255, 0.14)",
});

$("#lineChart2").sparkline([99, 125, 122, 105, 110, 124, 115], {
  type: "line",
  height: "70",
  width: "100%",
  lineWidth: "2",
  lineColor: "#f3545d",
  fillColor: "rgba(243, 84, 93, .14)",
});

$("#lineChart3").sparkline([105, 103, 123, 100, 95, 105, 115], {
  type: "line",
  height: "70",
  width: "100%",
  lineWidth: "2",
  lineColor: "#ffa534",
  fillColor: "rgba(255, 165, 52, .14)",
});
