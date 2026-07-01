$(function () {
  $("#prefixtable").DataTable();

  $(".edit-btn").click(function () {
    $("#prefix_id").val($(this).data("id"));

    $("#plant").val($(this).data("plant"));

    $("#prefix").val($(this).data("prefix"));

    window.scrollTo({
      top: 0,
      behavior: "smooth",
    });
  });

  $(".delete-btn").click(function () {
    let id = $(this).data("id");

    Swal.fire({
      title: "Delete Prefix?",

      icon: "warning",

      showCancelButton: true,
    }).then((result) => {
      if (result.isConfirmed) {
        let url = JSON.parse($("#prefix-config").html()).deleteUrlTemplate;

        url = url.replace("0", id);

        let form = $("<form>", {
          method: "POST",
          action: url,
        });

        form.append(
          $("<input>", {
            type: "hidden",
            name: "csrfmiddlewaretoken",
            value: $("[name=csrfmiddlewaretoken]").val(),
          }),
        );

        $("body").append(form);

        form.submit();
      }
    });
  });

  $("#cancelBtn").click(function () {
    $("#prefix_id").val("");

    $("#plant").val("");

    $("#prefix").val("");
  });

  $("#saveBtn").click(function () {
    Swal.fire({
      title: "Save Prefix?",

      icon: "question",

      showCancelButton: true,
    }).then((r) => {
      if (r.isConfirmed) {
        $("#prefixForm").submit();
      }
    });
  });
});
