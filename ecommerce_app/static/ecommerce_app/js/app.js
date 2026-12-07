document.addEventListener("DOMContentLoaded", () => {
  // Mobile navigation drawer toggle
  const navToggle = document.getElementById("navToggle");
  const navLinks = document.getElementById("navLinks");
  if (navToggle && navLinks) {
    navToggle.addEventListener("click", () => {
      const isOpen = navLinks.classList.toggle("open");
      navToggle.setAttribute("aria-expanded", String(isOpen));
    });
  }

  // Dismiss alert banners
  document.querySelectorAll(".alert-close").forEach((btn) => {
    btn.addEventListener("click", () => {
      const alert = btn.closest(".alert");
      if (alert) alert.remove();
    });
  });

  // Confirm delete actions
  document.querySelectorAll("[data-confirm]").forEach((el) => {
    el.addEventListener("submit", (event) => {
      const msg = el.getAttribute("data-confirm") || "Are you sure you want to delete this?";
      if (!window.confirm(msg)) {
        event.preventDefault();
      }
    });
  });

  // Auto-generate slug from name input when slug is empty
  const nameInput = document.getElementById("id_name");
  const slugInput = document.getElementById("id_slug");
  if (nameInput && slugInput) {
    let slugEditedManually = slugInput.value.trim().length > 0;
    slugInput.addEventListener("input", () => {
      slugEditedManually = slugInput.value.trim().length > 0;
    });
    nameInput.addEventListener("input", () => {
      if (!slugEditedManually) {
        slugInput.value = nameInput.value
          .toLowerCase()
          .trim()
          .replace(/[^a-z0-9\s-]/g, "")
          .replace(/\s+/g, "-")
          .replace(/-+/g, "-");
      }
    });
  }
});