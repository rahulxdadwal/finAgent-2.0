function esc(s) {
  return String(s ?? "—")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}
async function request(route, payload) {
  const response = await fetch("/api/" + route, {
    signal: AbortSignal.timeout(150000),
    ...(payload
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        }
      : {}),
  });
  if (!response.ok)
    throw Error(
      "The server could not complete this request (" + response.status + ").",
    );
  return response.json();
}
async function reportFor(state, refresh) {
  const payload = {
    ticker: state.ticker,
    horizon: state.months + "m",
    risk_profile: state.risk,
    max_debate_rounds: +state.rounds,
  };
  const key = JSON.stringify(payload);
  try {
    const cached = JSON.parse(sessionStorage.getItem("research"));
    if (!refresh && cached?.key === key && Date.now() - cached.time < 600000)
      return cached.value;
  } catch {}
  const value = await request("analyze", payload);
  if (!value.final_verdict) throw Error("No verdict was returned.");
  try {
    sessionStorage.setItem(
      "research",
      JSON.stringify({ key, time: Date.now(), value }),
    );
  } catch {}
  return value;
}
async function drawQuote(el) {
  try {
    const {
      closes: b,
      source,
      as_of,
    } = await request("quotes/" + el.dataset.symbol);
    const change = b.at(-1) / b.at(-2) - 1,
      lo = Math.min(...b),
      hi = Math.max(...b);
    el.title = source + " · " + as_of;
    el.querySelector("small").textContent =
      source === "Synthetic" ? "Simulated" : percent(change);
    const pts = b
      .map(
        (x, l) =>
          (l * 90) / (b.length - 1) +
          "," +
          (31 - (28 * (x - lo)) / (hi - lo || 1)),
      )
      .join(" ");
    el.insertAdjacentHTML(
      "beforeend",
      '<svg class="mini" viewBox="0 0 90 34"><polyline fill="none" stroke="' +
        (change > 0 ? "#80cabd" : "#f08f81") +
        '" stroke-width="1.5" points="' +
        pts +
        '"/></svg>',
    );
  } catch {
    el.querySelector("small").textContent = "Unavailable";
  }
}
