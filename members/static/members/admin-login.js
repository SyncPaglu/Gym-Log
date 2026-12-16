document.addEventListener("DOMContentLoaded", () => {
  const toggle = document.querySelector(".password-toggle");
  const password = document.getElementById(toggle?.getAttribute("aria-controls"));

  if (!toggle || !password) {
    return;
  }

  toggle.addEventListener("click", () => {
    const showPassword = password.type === "password";
    password.type = showPassword ? "text" : "password";
    toggle.setAttribute("aria-label", showPassword ? "Hide password" : "Show password");
    toggle.setAttribute("aria-pressed", String(showPassword));
  });
});
