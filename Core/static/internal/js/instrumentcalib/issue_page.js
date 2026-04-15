$(document).ready(function () {
  $("#issueinstrument").DataTable({
    pageLength: 10,
    ordering: true,
  });
  $(".issue-btn").click(function () {
    let requestId = $(this).data("id");
    let name = $(this).data("name");

    $("#requestId").val(requestId);

    $.ajax({
      url: "{% url 'get_instruments' %}",
      data: { name: name },
      success: function (data) {
        let dropdown = $("#instrumentDropdown");
        dropdown.empty();

        data.forEach((inst) => {
          dropdown.append(
            `<option value="${inst.id}"
                        data-desc="${inst.desc}"
                        data-due="${inst.due}"
                        data-last="${inst.last}"
                        data-cert="${inst.cert}"
                        data-part="${inst.part}">
                        ${inst.instrument_id}
                    </option>`,
          );
        });

        $("#issueModal").modal("show");
      },
    });
  });

  $("#instrumentDropdown").change(function () {
    let opt = this.options[this.selectedIndex];

    $("#desc").text(opt.getAttribute("data-desc"));
    $("#due").text(opt.getAttribute("data-due"));
    $("#last").text(opt.getAttribute("data-last"));
    $("#cert").text(opt.getAttribute("data-cert"));
    $("#part").text(opt.getAttribute("data-part"));
  });
});
