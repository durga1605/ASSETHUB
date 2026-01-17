document.addEventListener("DOMContentLoaded", function () {
  const fields = document.querySelectorAll("input[type='text'], textarea");

  fields.forEach((field) => {
    field.addEventListener("input", function () {
      this.value = this.value.toUpperCase();
    });
  });
});
