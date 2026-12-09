document.addEventListener("DOMContentLoaded", () => {
  const navToggle = document.getElementById("navToggle");
  const navLinks = document.getElementById("navLinks");
  if (navToggle && navLinks) {
    navToggle.addEventListener("click", () => {
      navLinks.classList.toggle("open");
    });
  }

  document.querySelectorAll(".alert-close").forEach((btn) => {
    btn.addEventListener("click", () => {
      const alertBox = btn.closest(".alert");
      if (alertBox) alertBox.remove();
    });
  });

  setTimeout(() => {
    document.querySelectorAll(".alert[data-autohide='true']").forEach((el) => {
      el.style.opacity = "0";
      setTimeout(() => el.remove(), 300);
    });
  }, 5000);
});
