// LifeLink - Client-side UX enhancements, navigation toggles, and validation helpers

document.addEventListener("DOMContentLoaded", () => {
  // Public navbar mobile toggle
  const navToggle = document.getElementById("navToggle");
  const navLinks = document.getElementById("navLinks");
  if (navToggle && navLinks) {
    navToggle.addEventListener("click", () => {
      navLinks.classList.toggle("open");
    });
  }

  // Dashboard sidebar mobile toggle
  const sidebarToggle = document.getElementById("sidebarToggle");
  const dashboardSidebar = document.getElementById("dashboardSidebar");
  if (sidebarToggle && dashboardSidebar) {
    sidebarToggle.addEventListener("click", () => {
      dashboardSidebar.classList.toggle("open");
    });
  }

  // Dismissible flash alerts
  document.querySelectorAll(".alert-close").forEach((btn) => {
    btn.addEventListener("click", () => {
      const alertEl = btn.closest(".alert");
      if (alertEl) alertEl.remove();
    });
  });

  // Toggle collapsible inline panels (e.g. Complete Donation / Fulfill Request / Reject forms)
  document.querySelectorAll("[data-toggle-target]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetId = btn.getAttribute("data-toggle-target");
      const target = document.getElementById(targetId);
      if (target) {
        target.hidden = !target.hidden;
      }
    });
  });

  // Prevent double form submission & show loading indicator on submit buttons
  document.querySelectorAll("form").forEach((form) => {
    form.addEventListener("submit", () => {
      if (!form.checkValidity()) return;
      const submitBtn = form.querySelector('button[type="submit"]');
      if (submitBtn && !submitBtn.dataset.noLoading) {
        submitBtn.dataset.originalText = submitBtn.textContent;
        submitBtn.disabled = true;
        submitBtn.textContent = "Processing...";
      }
    });
  });
});
