document.addEventListener("DOMContentLoaded", function () {
  function setupTagify(textareaName) {
    const input = document.querySelector(`textarea[name="${textareaName}"]`);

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

  const toTagify = setupTagify("to_emails");
  const ccTagify = setupTagify("cc_emails");
  const bccTagify = setupTagify("bcc_emails");
});
