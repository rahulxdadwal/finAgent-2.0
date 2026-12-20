const page = document.body.dataset.page,
  params = new URLSearchParams(location.search),
  i = (k) => icons[k];
const stocks = {
  NVDA: ["NVIDIA"],
  AAPL: ["Apple"],
  MSFT: ["Microsoft"],
  TSLA: ["Tesla"],
  AMZN: ["Amazon"],
  GOOGL: ["Alphabet"],
};
const requestedTicker = (params.get("ticker") || "AAPL")
  .trim()
  .toUpperCase()
  .replaceAll(".", "-");
const keys = Object.keys(stocks),
  valid = /^[A-Z][A-Z0-9.-]{0,9}$/,
  sym = valid.test(requestedTicker) ? requestedTicker : "",
  n = keys.indexOf(sym);
const options = {
  months: ["12", "3", "6", "24"],
  risk: ["Moderate", "Conservative", "Aggressive", "Defensive"],
  rounds: ["2", "1", "3"],
  years: ["2", "1", "5"],
};
const state = { ticker: sym };
for (let [k, o] of Object.entries(options))
  state[k] = o.includes(params.get(k)) ? params.get(k) : o[0];
const url = (p, x = {}) =>
  assets.href + p + ".html?" + new URLSearchParams({ ...state, ...x });
const navs = {
  index: "Research",
  debate: "Debate & risk",
  filings: "Filings",
  backtest: "Backtest",
  architecture: "System",
};
const icon = (k) =>
  !keys.includes(k)
    ? ""
    : '<span class="logo">' +
      logos[stocks[k][0].toLowerCase().replace("alphabet", "google")] +
      "</span>";
const percent = (v) => (v > 0 ? "+" : "") + (v * 100).toFixed(1) + "%";
const arrow = i("arrow-up-right");
const name =
  ["NVIDIA", "Apple Inc.", "Microsoft", "Tesla", "Amazon", "Alphabet"][n] ||
  sym;
function toggleTheme() {
  const next =
    document.documentElement.dataset.accent === "ice" ? "midnight" : "ice";
  setTheme(next);
  document
    .querySelector(".theme")
    .setAttribute("aria-pressed", next === "midnight");
  const link = new URL(location.href);
  link.searchParams.delete("theme");
  history.replaceState(null, "", link);
  paint();
}
document.title = name + " · " + navs[page] + " · FinAgent";
document.querySelector("header").innerHTML =
  '<a class="brand" href="' +
  url("index") +
  '"><svg viewBox="0 0 36 32" fill="currentColor"><path d="M0 30 12 2h7L7 30zm10 0L22 2h7L17 30zm13-8 8.5-20H36L27 22z"/></svg>FinAgent</a><nav aria-label="Workspace">' +
  Object.entries(navs)
    .map(
      ([k, x]) =>
        '<a class="' +
        (page === k ? "active" : "") +
        '" href="' +
        url(k) +
        (page === k ? '" aria-current="page">' : '">') +
        x +
        "</a>",
    )
    .join("") +
  '</nav><div class="tools">' +
  `<button class="theme" aria-label="Dark mode" title="Toggle dark mode" aria-pressed="${document.documentElement.dataset.accent === "midnight"}" onclick="toggleTheme()">
  <svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.7">
  <path class="moon" d="M20.7 13.2A9 9 0 0 1 10.8 3.3a9 9 0 1 0 9.9 9.9Z"/>
  <g class="sun"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5"/></g></svg></button>` +
  (page === "architecture"
    ? '<button onclick="search()">Find company</button>'
    : '<button class="settings" aria-label="Analysis settings" onclick="configure(0)">' +
      i("sliders-horizontal") +
      "<span>Analysis settings</span></button>") +
  `<button class="menu" aria-label="Menu" aria-expanded="false" onclick="this.setAttribute('aria-expanded',document.querySelector('nav').classList.toggle('open'))">` +
  i("menu") +
  "</button></div>";
const companyBtn =
  '<button class="company" onclick="search()">' +
  icon(sym) +
  '<span class="issuer">' +
  esc(name) +
  "</span>" +
  (n < 0 ? "" : ' <span class="sym">' + sym + "</span>") +
  i("chevron-down") +
  "</button>";
const toolbar =
  page === "index" ? "" : '<div class="toolbar">' + companyBtn + "</div>";
const stage =
  '<figure class="stage"><div class="plotbar"><div class="mode"><button id="mode" onclick="toggleMode()">60-day forecast ' +
  i("chevron-down") +
  '</button></div><div class="flex"><small>1,000 paths</small><button aria-label="Expand chart" class="expand" onclick="expand()">' +
  i("maximize-2") +
  '</button></div></div><canvas aria-label="Simulated return distribution by day"></canvas><div class="timeline"><button aria-label="Play forecast" onclick="play()" id="play">' +
  i("play") +
  '</button><input type="range" aria-label="Forecast day" min="1" max="60" value="60" id="day"><output>Day 60 / 60</output></div></figure>';
let mode = "surface",
  day = 60,
  timer;
function paint() {
  if (canvas)
    terrain(
      canvas,
      data,
      day,
      mode,
      getComputedStyle(canvas).getPropertyValue("--accent").trim(),
    );
}
const dialog = document.querySelector("dialog");
function show(title, body) {
  dialog.setAttribute("aria-label", title);
  dialog.innerHTML =
    '<div class="between"><h2>' +
    title +
    '</h2><button aria-label="Close" onclick="dialog.close()">' +
    i("x") +
    "</button></div>" +
    body;
  dialog.showModal();
}
dialog.onclick = (e) => {
  if (
    (e.target === dialog && e.clientX < dialog.getBoundingClientRect().left) ||
    e.clientX > dialog.getBoundingClientRect().right
  )
    dialog.close();
};
let directory;
function listCompanies() {
  return (directory ??= fetch(new URL("issuers.json", assets))
    .then((r) => {
      if (!r.ok) throw Error();
      return r.json();
    })
    .catch(() => {
      directory = null;
      return null;
    }));
}
function search() {
  show(
    "Find a company",
    '<input aria-label="Ticker or company" placeholder="Company name or ticker" autocomplete="off" autofocus><div id="matches"></div><p id="lookupHelp" role="status"></p>',
  );
  const field = dialog.querySelector("input"),
    matches = dialog.querySelector("#matches"),
    help = dialog.querySelector("#lookupHelp");
  const destination = page === "architecture" ? "index" : page;
  let entries,
    failed = false;
  const demos = () =>
    keys
      .map(
        (k) =>
          `<a class="choice quote" data-symbol="${k}" href="${url(destination, { ticker: k })}">${icon(k)}<span>${stocks[k][0]}</span><span class="symbol">${k}</span><small>…</small></a>`,
      )
      .join("");
  function filter() {
    const q = field.value.trim().toUpperCase().replaceAll(".", "-");
    if (!q) {
      matches.innerHTML = demos();
      matches.querySelectorAll(".quote").forEach(drawQuote);
      help.textContent =
        "Six cached demos. Search by name or ticker for on-demand US company research.";
      return;
    }
    if (!entries && !failed) {
      matches.innerHTML = "";
      help.textContent = "Loading the company directory…";
      return;
    }
    const results = [];
    for (const [ticker, [company, , exchange]] of entries || []) {
      const label = company.toUpperCase();
      const score =
        ticker === q
          ? 0
          : label === q
            ? 1
            : ticker.startsWith(q)
              ? 2
              : label.startsWith(q)
                ? 3
                : label.includes(q) ||
                    (ticker === "GOOGL" && "GOOGLE".startsWith(q))
                  ? 4
                  : 5;
      if (score < 5) results.push({ ticker, company, exchange, score });
    }
    results.sort((a, b) => a.score - b.score);
    if (failed && valid.test(q))
      results.push({ ticker: q, company: "Try this symbol", exchange: "" });
    matches.innerHTML =
      results
        .slice(0, 8)
        .map(({ ticker, company, exchange }) => {
          const cached =
            keys.includes(ticker) &&
            state.months === "12" &&
            state.risk === "Moderate" &&
            state.rounds === "2";
          return `<a class="choice listing" href="${esc(url(destination, { ticker }))}"><strong>${esc(ticker)}</strong><span>${esc(company)}</span><small>${cached ? "Demo" : esc(exchange)}</small></a>`;
        })
        .join("") || "<p>No matches. Try a company name or US ticker.</p>";
    help.textContent = failed
      ? "Directory unavailable. Enter an exact ticker."
      : "Reports need comparable annual filings and price history. Coverage varies by company.";
  }
  field.oninput = filter;
  field.onkeydown = async (e) => {
    if (e.key === "Enter" || e.key === "ArrowDown") {
      e.preventDefault();
      if (!entries && field.value.trim()) {
        const query = field.value;
        await listCompanies();
        if (!field.isConnected || field.value !== query || !dialog.open) return;
      }
      const first = matches.querySelector("a");
      if (e.key === "Enter") first?.click();
      else first?.focus();
    }
  };
  matches.onkeydown = (e) => {
    if (!["ArrowUp", "ArrowDown"].includes(e.key)) return;
    e.preventDefault();
    if (e.key === "ArrowUp") (e.target.previousElementSibling || field).focus();
    else e.target.nextElementSibling?.focus();
  };
  field.focus();
  filter();
  listCompanies().then((data) => {
    entries = Object.entries(data || {});
    failed = !data;
    if (field.isConnected && field.value.trim()) filter();
  });
}
function configure(j) {
  let labels = ["Investment horizon", "Risk profile", "Debate rounds"];
  show(
    "Analysis settings",
    "<form>" +
      ["months", "risk", "rounds"]
        .map(
          (k, l) =>
            "<label>" +
            labels[l] +
            '<select name="' +
            k +
            '">' +
            options[k]
              .map(
                (x) =>
                  '<option value="' +
                  x +
                  '" ' +
                  (state[k] === x ? "selected" : "") +
                  ">" +
                  x +
                  (l === 0 ? " months" : "") +
                  "</option>",
              )
              .join("") +
            "</select></label>",
        )
        .join("") +
      '<p>The simulation covers 60 trading days regardless of investment horizon.</p><button class="run">Run fresh analysis ' +
      i("arrow-right") +
      "</button></form>",
  );
  dialog.querySelectorAll("select")[j].focus();
  dialog.querySelector("form").onsubmit = (e) => {
    e.preventDefault();
    location.href = url("index", {
      ...Object.fromEntries(new FormData(e.target)),
      refresh: 1,
    });
  };
}
function run() {
  location.href = url(page, { refresh: 1 });
}
function toggleMode() {
  show(
    "Forecast view",
    ["surface", "paths"]
      .map(
        (x, j) =>
          '<button class="choice" onclick="setMode(\'' +
          x +
          "')\">" +
          ["60-day forecast", "Simulated paths"][j] +
          (mode === x ? i("check") : "") +
          "</button>",
      )
      .join("") +
      "<p>Each ridge shows one day of simulated returns. Higher points mark returns that occur more often. Use the timeline to isolate a day.</p>",
  );
}
function setMode(x) {
  mode = x;
  dialog.close();
  document.querySelector("#mode").innerHTML =
    (mode === "surface" ? "60-day forecast" : "Simulated paths") +
    " " +
    i("chevron-down");
  canvas.setAttribute(
    "aria-label",
    mode === "surface"
      ? "60-day forecast by day"
      : "Simulated returns over 60 days",
  );
  paint();
}
function expand() {
  let full = document.querySelector(".stage").classList.toggle("full");
  document.body.style.overflow = full ? "hidden" : "";
  document.querySelector(".expand").innerHTML = i(
    full ? "minimize-2" : "maximize-2",
  );
  document
    .querySelector(".expand")
    .setAttribute("aria-label", full ? "Exit full screen" : "Expand chart");
}
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !dialog.open && document.querySelector(".full"))
    expand();
  if (e.key === "Escape" && document.querySelector("nav.open"))
    document.querySelector(".menu").click();
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
    e.preventDefault();
    search();
  }
});
function stop() {
  clearInterval(timer);
  timer = null;
  let b = document.querySelector("#play");
  b.innerHTML = i("play");
  b.setAttribute("aria-label", "Play forecast");
}
function setDay(x) {
  day = Math.max(1, Math.min(60, x));
  const slider = document.querySelector("#day");
  slider.value = day;
  slider.style.setProperty("--elapsed", ((day - 1) / 59) * 100 + "%");
  document.querySelector("output").textContent = "Day " + day + " / 60";
  paint();
}
function play() {
  if (timer) {
    stop();
    return;
  }
  if (day === 60) setDay(1);
  let b = document.querySelector("#play");
  b.innerHTML = i("pause");
  b.setAttribute("aria-label", "Pause forecast");
  timer = setInterval(() => {
    setDay(day + 1);
    if (day === 60) stop();
  }, 83);
}
function bindChart() {
  new ResizeObserver(paint).observe(canvas);
  paint();
  let slider = document.querySelector("#day");
  slider.oninput = () => {
    stop();
    setDay(+slider.value);
  };
  let drag = false;
  function seek(e) {
    let a = canvas.getBoundingClientRect(),
      f = (e.clientX - a.left) / a.width;
    setDay(
      Math.round(
        60 *
          (mode === "paths"
            ? (f * a.width) / (a.width - 61)
            : (0.63 - f) / 0.245),
      ),
    );
  }
  canvas.onpointerdown = (e) => {
    stop();
    drag = true;
    canvas.setPointerCapture(e.pointerId);
    seek(e);
  };
  canvas.onpointermove = (e) => {
    if (drag) seek(e);
  };
  canvas.onlostpointercapture = () => (drag = false);
}
let report, rounds, data, canvas, backtest;
function overview() {
  const v = report.final_verdict;
  const verdict = v.action
    .replace("_", " ")
    .toLowerCase()
    .replace(/^./, (c) => c.toUpperCase());
  const signal = (v.ml_direction_prediction || "neutral")
    .replace(/_(UP|DOWN)$/, "")
    .replaceAll("_", " ")
    .toLowerCase();
  return (
    '<div class="hero"><div class="insight">' +
    companyBtn +
    '<h1 aria-label="Model verdict: ' +
    esc(verdict) +
    '" class="' +
    (verdict.includes(" ") ? "long" : "") +
    '">' +
    esc(verdict) +
    "</h1><p>Five-day signal: <b>" +
    esc(signal) +
    "</b>" +
    '</p><div class="statistics"><div><strong>' +
    Math.round(v.confidence_score * 100) +
    "%</strong><small>Model score</small></div><div><strong>" +
    v.target_allocation_pct +
    '%</strong><small>Target allocation</small></div></div><a class="read" href="' +
    url("debate") +
    '">Read the debate</a></div>' +
    stage +
    "</div>"
  );
}
function sources() {
  show(
    "Data sources",
    `<p>Research demo only. Scores follow model rules and do not measure the probability of a profit. Forecasts are simulated.</p><p>Prices: ${esc(report.risk_metrics.market_source)}. The forecast uses ${report.risk_metrics.monte_carlo.num_simulations.toLocaleString("en-US")} simulated paths over 60 trading days.</p><p>The model runs ${rounds.length} debate round${rounds.length === 1 ? "" : "s"} for a ${state.months}-month horizon and ${state.risk.toLowerCase()} risk.</p>`,
  );
}
async function init() {
  if (!sym) {
    content.innerHTML =
      '<main><div class="waiting">Invalid ticker.<button class="read" onclick="search()">Find a company</button></div></main>';
    return;
  }
  if (page === "architecture") {
    content.innerHTML = "<main>" + details() + "</main>";
    return;
  }
  content.innerHTML =
    "<main>" +
    toolbar +
    '<div id="view" aria-live="polite"><div class="waiting" role="status">Loading ' +
    sym +
    "…</div></div>" +
    "</main>";
  const view = document.querySelector("#view");
  if (n < 0) listCompanies();

  const refresh = params.has("refresh");
  const demoLink = url("index", {
    ticker: keys.includes(sym) ? sym : "AAPL",
    months: "12",
    rounds: "2",
    risk: "Moderate",
    demo: 1,
  });
  const fallback =
    '<a class="read" href="' +
    demoLink +
    '">Open cached ' +
    (keys.includes(sym) ? sym : "AAPL") +
    " demo</a>";
  const match =
    keys.includes(sym) &&
    state.months === "12" &&
    state.risk === "Moderate" &&
    state.rounds === "2";
  if (refresh || !match)
    view
      .querySelector(".waiting")
      .insertAdjacentHTML(
        "beforeend",
        "<p>Fetching filings and price history. The first request may take a minute.</p>" +
          fallback,
      );
  try {
    let warning = "";
    if (refresh) history.replaceState(null, "", url(page));
    try {
      report =
        params.has("demo") && match
          ? await snapshot(sym)
          : await reportFor(state, refresh);
    } catch (error) {
      if (!refresh || !match) throw error;
      report = await snapshot(sym);
      warning = "Fresh analysis unavailable. Showing the cached report.";
    }
    if (report.generated_at && (params.has("demo") || warning)) {
      try {
        sessionStorage.removeItem("research");
      } catch {}
    }
    const missing = [
      ["EBITDA margin", report.fundamentals.ebitda_margin],
      ["debt to equity", report.fundamentals.debt_to_equity],
      ["news sentiment", report.sentiment.sample_news?.length],
    ]
      .filter(([, m]) => !m)
      .map(([label]) => label);
    if (missing.length && page !== "backtest")
      warning +=
        " Missing data for " +
        sym +
        " — " +
        missing.join(", ") +
        ". Excluded from this analysis.";
    rounds = [...new Set(report.debate_history.map((t) => t.round_number))];
    if (page === "index" || page === "debate")
      data = distribution(report.risk_metrics.monte_carlo);
    let cachedBacktest = false;
    if (page === "backtest") {
      if (report.generated_at) {
        backtest = await snapshot(sym + "-" + state.years + "y");
        cachedBacktest = true;
      } else {
        try {
          backtest = await request("backtest", {
            ticker: sym,
            period: state.years + "y",
          });
        } catch (error) {
          if (!keys.includes(sym)) throw error;
          backtest = await snapshot(sym + "-" + state.years + "y");
          cachedBacktest = true;
        }
      }
    }
    const cached = Boolean(report.generated_at);
    const label = cached
      ? "Cached demo, " +
        new Date(report.generated_at).toLocaleDateString("en-GB", {
          day: "numeric",
          month: "short",
          year: "numeric",
        })
      : report.risk_metrics.price_as_of
        ? "API report · Prices through " +
          shortDate(report.risk_metrics.price_as_of)
        : "API report";

    view.innerHTML =
      (warning ? '<p class="notice" role="status">' + warning + "</p>" : "") +
      (page === "index" ? overview() : details()) +
      `<footer class="source"><span>${esc(label)}${cachedBacktest && !cached ? " (cached backtest)" : ""}</span><span>${page === "backtest" ? `${state.years}-year backtest vs ${esc(backtest.benchmark)}` : `${state.months} months, ${state.risk.toLowerCase()} risk`}</span><button onclick="sources()">Data sources</button></footer>`;
    if (n < 0)
      listCompanies().then((directory) => {
        const label = directory?.[sym]?.[0];
        const node = document.querySelector(".issuer");
        if (label && node) {
          node.textContent = sym + " · " + label;
          node.title = label;
          document.title = label + " · " + navs[page] + " · FinAgent";
        }
      });
    canvas = document.querySelector("canvas");
    if (canvas) bindChart();
    if (page === "backtest") bindPerformance();
  } catch (e) {
    console.warn(e);
    view.innerHTML =
      '<div class="waiting">Could not load ' +
      sym +
      ". " +
      (e.status === 422
        ? "Comparable annual filing data is unavailable."
        : "Required data or the analysis service is unavailable.") +
      '<button class="read" onclick="search()">Find another company</button><button class="read" onclick="run()">Retry ' +
      arrow +
      "</button>" +
      fallback +
      "</div>";
  }
}
init();
