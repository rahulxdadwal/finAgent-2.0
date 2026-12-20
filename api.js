function esc(s) {
  return String(s ?? "—")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}
const assets = new URL(".", document.currentScript.src);
const apiRoot = document.currentScript.dataset.api || "/api/";
async function snapshot(key) {
  const r = await fetch(new URL("demo/" + key + ".json", assets));
  if (!r.ok) throw Error("Snapshot unavailable");
  return r.json();
}
const watchlist = snapshot("quotes").catch(() => ({}));
async function request(route, payload) {
  const response = await fetch(apiRoot + route, {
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
    throw Object.assign(new Error("Request failed"), {
      status: response.status,
    });
  return response.json();
}
async function reportFor(state, refresh) {
  const payload = {
    ticker: state.ticker,
    horizon: state.months + "m",
    risk_profile: state.risk,
    max_debate_rounds: +state.rounds,
  };
  const key = "verified-v2:" + JSON.stringify(payload);
  try {
    const cached = JSON.parse(sessionStorage.getItem("research"));
    if (!refresh && cached?.key === key && Date.now() - cached.time < 600000)
      return cached.value;
  } catch {}
  if (
    !refresh &&
    keys.includes(state.ticker) &&
    state.months === "12" &&
    state.risk === "Moderate" &&
    state.rounds === "2"
  ) {
    try {
      return await snapshot(state.ticker);
    } catch {}
  }
  const value = await request("analyze", payload);
  if (
    value.ticker !== state.ticker ||
    value.risk_metrics?.market_source === "Synthetic" ||
    !value.final_verdict
  )
    throw Error("No verdict was returned.");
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
    const { closes: b, source, as_of } = (await watchlist)[el.dataset.symbol];
    const change = b.at(-1) / b.at(-2) - 1,
      lo = Math.min(...b),
      hi = Math.max(...b);
    el.title = "Cached · " + source + " · " + as_of;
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
