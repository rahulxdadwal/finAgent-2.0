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
const keys = Object.keys(stocks),
  valid = /^[A-Z][A-Z0-9.-]{0,9}$/,
  sym = valid.test(params.get("ticker")) ? params.get("ticker") : "AAPL",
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
document.title = name + " · " + navs[page] + " · FinAgent";
document.querySelector("header").innerHTML =
  '<a class="brand" href="' +
  url("index") +
  '"><svg viewBox="0 0 36 32" fill="currentColor"><path d="M0 30 12 2h7L7 30zm10 0L22 2h7L17 30zm13-8 8.5-20H36L27 22z"/></svg>FinAgent</a><nav>' +
  Object.entries(navs)
    .map(
      ([k, x]) =>
        '<a class="' +
        (page === k ? "active" : "") +
        '" href="' +
        url(k) +
        '">' +
        x +
        "</a>",
    )
    .join("") +
  '</nav><div class="tools"><small>Research only</small><button onclick="search()" aria-label="Find company">' +
  i("search") +
  '<kbd>⌘ K</kbd></button><button class="menu" aria-label="Menu" onclick="document.querySelector(\'nav\').classList.toggle(\'open\')">' +
  i("menu") +
  "</button></div>";
const companyBtn =
  '<button class="company" onclick="search()">' +
  icon(sym) +
  name +
  ' <span class="sym">' +
  sym +
  "</span>" +
  i("chevron-down") +
  "</button>";
const toolbar =
  '<div class="toolbar">' +
  companyBtn +
  '<button class="compact" onclick="configure(0)">' +
  i("sliders-horizontal") +
  "Settings</button>" +
  '<div class="controls">' +
  [
    state.months + " months",
    state.risk + " risk",
    state.rounds + " round" + (state.rounds === "1" ? "" : "s"),
  ]
    .map(
      (x, j) =>
        '<button onclick="configure(' +
        j +
        ')">' +
        x +
        i("chevron-down") +
        "</button>",
    )
    .join("") +
  '<button class="run" onclick="run()">' +
  i("play") +
  "Run fresh analysis</button></div></div>";
function mini(k) {
  return (
    '<a data-symbol="' +
    k +
    '" class="quote ' +
    (sym === k ? "active" : "") +
    '" href="' +
    url(page, { ticker: k }) +
    '">' +
    icon(k) +
    "<div>" +
    k +
    "<small>…</small></div></a>"
  );
}
const strip =
  '<div class="strip" aria-label="Daily changes">' +
  ["AAPL", "NVDA", "MSFT", "TSLA", "AMZN", "GOOGL"].map(mini).join("") +
  "</div>";
const stage =
  '<figure class="stage"><div class="plotbar"><div class="mode"><button id="mode" onclick="toggleMode()">Return distribution ' +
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
  if (canvas) terrain(canvas, data, day, mode);
}
const dialog = document.querySelector("dialog");
function show(title, body) {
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
function search() {
  show(
    "Find a company",
    '<input aria-label="Ticker or company" placeholder="Name or symbol" autofocus><div id="matches"></div>',
  );
  let field = dialog.querySelector("input");
  function filter() {
    let x = field.value.trim().toLowerCase();
    dialog.querySelector("#matches").innerHTML =
      keys
        .filter((k) =>
          (k + " " + stocks[k][0] + (k === "GOOGL" ? " google" : ""))
            .toLowerCase()
            .includes(x),
        )
        .map(
          (k) =>
            '<a class="choice flex" href="' +
            url(page === "architecture" ? "index" : page, { ticker: k }) +
            '">' +
            icon(k) +
            stocks[k][0] +
            "<small>" +
            k +
            "</small></a>",
        )
        .join("") +
      (valid.test(x.toUpperCase()) && !keys.includes(x.toUpperCase())
        ? '<a class="choice flex" href="' +
          url("index", { ticker: x.toUpperCase() }) +
          '">Analyze ' +
          x.toUpperCase() +
          "</a>"
        : "");
  }
  field.focus();
  field.oninput = filter;
  filter();
  field.onkeydown = (e) => {
    if (e.key === "Enter") dialog.querySelector(".choice")?.click();
  };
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
      '<p>The simulation covers 60 trading days regardless of investment horizon.</p><button class="run">Apply and run ' +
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
  location.href = url("index", { refresh: 1 });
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
          ["Return distribution", "Simulated paths"][j] +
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
    (mode === "surface" ? "Return distribution" : "Simulated paths") +
    " " +
    i("chevron-down");
  canvas.setAttribute(
    "aria-label",
    mode === "surface"
      ? "Return distribution by day"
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
  document.querySelector("#day").value = day;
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
  const summary =
    "The " +
    state.months +
    "-month model targets a " +
    v.target_allocation_pct +
    "% position at " +
    state.risk.toLowerCase() +
    " risk. The five-day signal is " +
    (v.ml_direction_prediction || "neutral")
      .replace(/_(UP|DOWN)$/, "")
      .replaceAll("_", " ")
      .toLowerCase() +
    ".";
  return (
    '<div class="hero"><div class="insight"><div class="eyebrow">Model verdict</div><h1 class="' +
    (verdict.includes(" ") ? "long" : "") +
    '">' +
    esc(verdict) +
    "</h1><p>" +
    esc(summary) +
    '</p><div class="statistics"><div><strong>' +
    Math.round(v.confidence_score * 100) +
    "%</strong><small>Confidence</small></div><div><strong>" +
    v.target_allocation_pct +
    '%</strong><small>Target allocation</small></div></div><a class="read" href="' +
    url("debate") +
    '">Read the debate ' +
    arrow +
    "</a></div>" +
    stage +
    "</div>"
  );
}
async function init() {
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
    strip +
    "</main>";
  const view = document.querySelector("#view");
  document.querySelectorAll(".quote").forEach(drawQuote);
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
    " demo · Default settings</a>";
  const match =
    keys.includes(sym) &&
    state.months === "12" &&
    state.risk === "Moderate" &&
    state.rounds === "2";
  if (refresh || !match)
    view.querySelector(".waiting").insertAdjacentHTML("beforeend", fallback);
  try {
    let warning = "";
    if (refresh) history.replaceState(null, "", url("index"));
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
      ? "Cached demo · " +
        new Date(report.generated_at).toLocaleDateString("en-GB", {
          day: "numeric",
          month: "short",
          year: "numeric",
        })
      : "API report";
    document.querySelector(".tools small").textContent = label;
    view.innerHTML =
      (warning ? '<p class="notice" role="status">' + warning + "</p>" : "") +
      (page === "index" ? overview() : details()) +
      '<div class="source">' +
      esc(label) +
      (cachedBacktest && !cached ? " · Cached backtest" : "") +
      " · Research only · Prices: " +
      esc(report.risk_metrics.market_source) +
      " · Results may include simulated inputs</div>";
    canvas = document.querySelector("canvas");
    if (canvas) bindChart();
  } catch (e) {
    console.error(e);
    view.innerHTML =
      '<div class="waiting">Could not load ' +
      sym +
      '. Check the symbol or try again.<button class="read" onclick="run()">Retry ' +
      arrow +
      "</button>" +
      fallback +
      "</div>";
  }
}
init();
