setTimeout(function () {
  const err = document.getElementById("login-error");
  if (err) {
    err.style.transition = "opacity 0.5s ease";
    err.style.opacity = "0";
    setTimeout(() => err.remove(), 500);
  }
}, 5000);
