document.addEventListener("DOMContentLoaded", function () {
  function setupTagify(input) {
    if (!input) return null;
    const tagify = new Tagify(input, {
      pattern: /^[a-zA-Z0-9._%+-]+@lgb\.co\.in$/,
      dropdown: {
        enabled: 0,
      },
    });

    tagify.on("invalid", function (e) {
      Swal.fire({
        icon: "error",
        title: "Invalid Email",
        text: "Only @lgb.co.in email addresses are allowed!",
      });
    });

    return tagify;
  }

  const tagifyInputs = document.querySelectorAll("textarea.email-tagify");
  tagifyInputs.forEach(function (input) {
    setupTagify(input);
  });
});
