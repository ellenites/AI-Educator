// Small JS to toggle light/dark theme and persist preference in localStorage.
// Drops a theme toggle behavior you can hook to a button with id="theme-toggle".

(function () {
  const key = "mentara_theme";
  const btn = document.getElementById("theme-toggle");
  // apply saved preference or system preference
  const saved = localStorage.getItem(key);
  if (saved === "dark" || (!saved && window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches)) {
    document.body.classList.add("theme-dark");
  } else {
    document.body.classList.remove("theme-dark");
  }

  // toggle handler
  if (btn) {
    btn.addEventListener("click", () => {
      const isDark = document.body.classList.toggle("theme-dark");
      localStorage.setItem(key, isDark ? "dark" : "light");
      // accessible label update if present
      btn.setAttribute("aria-pressed", isDark ? "true" : "false");
    });
  }
})();