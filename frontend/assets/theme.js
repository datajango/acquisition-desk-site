const button = document.querySelector("[data-theme-toggle]");
try {
  document.documentElement.dataset.theme =
    localStorage.getItem("acquisition-theme") || "dark";
} catch {}
button?.addEventListener("click", () => {
  const next =
    document.documentElement.dataset.theme === "light" ? "dark" : "light";
  document.documentElement.dataset.theme = next;
  try {
    localStorage.setItem("acquisition-theme", next);
  } catch {}
  button.setAttribute(
    "aria-label",
    `Use ${next === "light" ? "dark" : "light"} theme`,
  );
});
