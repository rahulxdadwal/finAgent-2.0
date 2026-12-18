// Set the palette before the stylesheet loads, including on direct report links.
function setTheme(theme) {
  document.documentElement.dataset.accent = theme;
  try {
    localStorage.setItem("finagent-theme", theme);
  } catch {}
}
{
  const requested = new URLSearchParams(location.search).get("theme");
  if (requested === "midnight" || requested === "ice") setTheme(requested);
  else {
    let saved;
    try {
      saved = localStorage.getItem("finagent-theme");
    } catch {}
    document.documentElement.dataset.accent =
      saved === "midnight" ? "midnight" : "ice";
  }
}
