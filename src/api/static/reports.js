const steps = [
  [
    "Collect evidence",
    "FinAgent calculates ratios from annual SEC filings. News coverage provides a separate sentiment signal.",
  ],
  [
    "Estimate risk",
    "The risk model measures historical losses and simulates 1,000 possible 60-day paths.",
  ],
  [
    "Compare arguments",
    "Rule-based bull and bear agents challenge one another’s assumptions across the selected number of rounds.",
  ],
  [
    "Size the position",
    "The arbiter combines the evidence into a verdict, confidence estimate and target allocation.",
  ],
  [
    "Test a strategy",
    "The backtest compares a separate rules-based strategy with SPY. It does not measure the arbiter’s past accuracy.",
  ],
];
function processView(j) {
  return (
    "<h2>" +
    steps[j][0] +
    "</h2><p>" +
    steps[j][1] +
    '</p><a class="read" href="' +
    url(["filings", "debate", "debate", "index", "backtest"][j]) +
    '">View ' +
    ["filings", "risk", "debate", "verdict", "backtest"][j] +
    " " +
    arrow +
    "</a>"
  );
}
function step(j) {
  document.querySelector("#process").innerHTML = processView(j);
  document
    .querySelectorAll(".step")
    .forEach((el, k) => el.classList.toggle("on", j === k));
}
function rows(list) {
  return list
    .map(
      ([x, y]) =>
        '<div class="flexline"><span>' +
        x +
        "</span><strong>" +
        y +
        "</strong></div>",
    )
    .join("");
}
function roundTo(j) {
  document.querySelector("#cases").innerHTML = casebook(j);
  document
    .querySelectorAll(".round")
    .forEach((x, k) => x.classList.toggle("on", k === j));
}
function histogram(a) {
  let counts = Array(70).fill(0);
  for (let v of a)
    counts[Math.min(69, Math.max(0, Math.floor(35 + (v / data.vol) * 11)))]++;
  return counts
    .map(
      (v, j) =>
        '<span style="height:' +
        (100 * v) / Math.max(...counts) +
        "%;background:" +
        (j < 35 ? "var(--benchmark)" : "var(--series)") +
        '"></span>',
    )
    .join("");
}
function casebook(j) {
  return report.debate_history
    .filter((x) => x.round_number === rounds[j])
    .map(
      (x) =>
        "<h3>" +
        esc(x.speaker) +
        " · " +
        Math.round(x.conviction_score * 100) +
        "%</h3><p>" +
        esc(x.thesis_title) +
        "</p><details><summary>Evidence and rebuttals</summary><ul>" +
        [
          ...x.upside_downside_catalysts,
          ...x.counter_arguments,
          ...x.evidence_citations,
        ]
          .map((v) => "<li>" + esc(v) + "</li>")
          .join("") +
        "</ul></details>",
    )
    .join("");
}
function details() {
  let left = "",
    right = "",
    title = "",
    eyebrow = "",
    lead = "";
  if (page === "debate") {
    const r = report.risk_metrics,
      m = r.monte_carlo,
      v = report.final_verdict;
    eyebrow = "Debate & risk";
    title = "Investment case";
    lead =
      esc(
        v.action
          .toLowerCase()
          .replace("_", " ")
          .replace(/^./, (c) => c.toUpperCase()),
      ) +
      " with " +
      Math.round(v.confidence_score * 100) +
      "% model confidence over " +
      state.months +
      " months.";
    left =
      '<div class="flex turns">' +
      rounds
        .map(
          (x, j) =>
            '<button class="round ' +
            (!j ? "on" : "") +
            '" onclick="roundTo(' +
            j +
            ')">Round ' +
            x +
            "</button>",
        )
        .join("") +
      '</div><div id="cases">' +
      casebook(0) +
      "</div><details><summary>Model rationale</summary><p>" +
      esc(v.synthesis_summary) +
      "</p></details><details><summary>What to monitor</summary><ul>" +
      v.key_risks_to_monitor.map((x) => "<li>" + esc(x) + "</li>").join("") +
      "</ul></details>";
    right =
      '<h2>60-day scenarios</h2><div class="distribution">' +
      histogram(data.days.at(-1).sample) +
      "</div>" +
      rows([
        ["5th percentile", "$" + m.percentile_5th],
        ["Median price", "$" + m.median_terminal_price],
        ["95th percentile", "$" + m.percentile_95th],
        ["Probability of gain", Math.round(m.prob_positive_return * 100) + "%"],
      ]) +
      "<details><summary>Risk metrics</summary>" +
      rows([
        ["Daily VaR (95%)", r.var_95_historical + "%"],
        ["Expected shortfall", r.cvar_95 + "%"],
        ["Annual volatility", r.annualized_volatility + "%"],
        ["Max drawdown", r.max_drawdown + "%"],
        ["Beta vs. SPY", r.beta_against_spy],
        ["Correlation", r.correlation_spy],
        ["Sharpe ratio", r.sharpe_ratio],
        ["Sortino ratio", r.sortino_ratio],
      ]) +
      "</details>";
  }
  if (page === "filings") return filings();
  if (page === "backtest") return performanceView();
  if (page === "architecture") {
    eyebrow = "System";
    title = "How FinAgent works";
    lead =
      "Select a stage to follow the research process from company filings to a position size.";
    left = steps
      .map(
        (x, j) =>
          '<button class="step ' +
          (!j ? "on" : "") +
          '" onclick="step(' +
          j +
          ')"><small>0' +
          (j + 1) +
          "</small>" +
          x[0] +
          i("arrow-right") +
          "</button>",
      )
      .join("");
    right = '<div id="process">' + processView(0) + "</div>";
  }
  return (
    '<div class="detail"><div class="lead"><div><h1>' +
    title +
    "</h1></div><p>" +
    lead +
    '</p></div><div class="split"><section>' +
    left +
    "</section><section>" +
    right +
    "</section></div></div>"
  );
}
function shortDate(value) {
  return new Date(value).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
}
function metricRow(m, label) {
  if (!m) return rows([[label, "Unavailable"]]);
  const c = m.citation;
  const amount =
    m.unit === "USD"
      ? new Intl.NumberFormat("en-US", {
          style: "currency",
          currency: "USD",
          notation: "compact",
          maximumFractionDigits: 2,
        }).format(m.value)
      : m.unit === "USD (Billions)"
        ? `$${m.value}B`
        : m.value +
          (m.unit === "percentage"
            ? "%"
            : m.unit === "ratio"
              ? "×"
              : " " + m.unit);
  return `<details><summary>${label}<strong>${esc(amount)}</strong></summary>
 ${c ? `<p>${[c.filing_type, c.fiscal_period, c.section].map(esc).join(" · ")}</p><p>${esc(c.verbatim_excerpt)}</p><small>FinAgent calculation · ${esc(c.chunk_id)}</small>` : "<p>No source excerpt available.</p>"}</details>`;
}
function filings() {
  const f = report.fundamentals,
    s = report.sentiment;
  const share = ["Bullish", "Neutral", "Bearish"].map((label) => [
    label,
    Number(s[label.toLowerCase() + "_percentage"]),
  ]);
  return `<div class="detail sheet">
 <div class="sheetTitle"><h1>Annual results <span>${esc(f.fiscal_year)}</span></h1><span>${/^\d+$/.test(f.cik) && /^\d{10}-\d{2}-\d{6}$/.test(f.accession) ? `<a class="read" href="https://www.sec.gov/Archives/edgar/data/${f.cik}/${f.accession.replaceAll("-", "")}/${f.accession}-index.html">View 10-K ↗</a>` : "Unverified figures"}</span></div>
 <div class="columns">
 <section><h2>Financial statements</h2>
 ${metricRow(f.revenue_growth, "Revenue growth (YoY)")}
 ${metricRow(f.ebitda_margin, "Est. EBITDA margin")}
 ${metricRow(f.debt_to_equity, "Long-term debt / equity")}
 ${metricRow(f.free_cash_flow, "Free cash flow")}</section>
 <section><h2>News sentiment</h2>
 ${
   s.sample_news?.length
     ? `<div class="signalLine"><strong>${esc(s.sentiment_label)}</strong><span>Composite score &nbsp; ${esc(s.composite_sentiment_score)}</span></div>
 <div class="mix" aria-hidden="true">${share.map(([, v]) => `<div style="flex:${v}"></div>`).join("")}</div>
 <div class="shares">${share.map(([label, v]) => `<span>${label}<b>${v}%</b></span>`).join("")}</div>`
     : "<p>No recent headlines available to score.</p>"
 }</section></div>
 <section class="coverage"><h2>Sample headlines</h2>
 ${
   s.sample_news
     ?.map(
       (
         x,
       ) => `<details><summary><span>${esc(x.source)}<time>${shortDate(x.published_date)}</time></span><span>${esc(x.headline)}</span><em>${esc(x.raw_sentiment)}</em></summary>
 <p>Sentiment score &nbsp; ${esc(x.sentiment_score)} &emsp; Time weight &nbsp; ${Math.round(x.time_decay_weight * 100)}%</p></details>`,
     )
     .join("") || "<p>No headlines available.</p>"
 }</section></div>`;
}

function signed(v) {
  return (v > 0 ? "+" : "") + v.toFixed(2);
}
function performanceView() {
  const b = backtest,
    gap = b.total_return_pct - b.benchmark_return_pct;
  return `<div class="detail sheet">
 <div class="sheetTitle"><h1>Strategy returns</h1><div class="period" role="group" aria-label="Backtest period">
 ${[1, 2, 5].map((y) => `<a href="${esc(url(page, { years: y }))}" ${y == state.years ? 'aria-current="true"' : ""}>${y}Y</a>`).join("")}</div></div>
 <div class="columns performance">
 <section>
 <div class="totals">${[
   ["Strategy", b.total_return_pct],
   [esc(b.benchmark), b.benchmark_return_pct],
   ["Difference", gap],
 ]
   .map(
     ([label, n], j) =>
       `<div>${label}<strong>${signed(n)}${j === 2 ? " pp" : "%"}</strong></div>`,
   )
   .join("")}</div>
 <div id="history"></div>
 </section>
 <section><h2>Risk and execution</h2>
 ${rows([
   ["Annualized return", esc(b.cagr_pct) + "%"],
   ["Sharpe ratio", esc(b.sharpe_ratio)],
   ["Sortino ratio", esc(b.sortino_ratio)],
   ["Max drawdown", esc(b.max_drawdown_pct) + "%"],
   ["Trades", esc(b.total_trades)],
   ["Win rate", b.win_rate_pct == null ? "—" : esc(b.win_rate_pct) + "%"],
 ])}
 <details><summary>Strategy details</summary><p>${esc(b.strategy_name)}. Simulated trades use the closing price on the signal date and a 0.1% fee per order. The strategy runs independently of the research verdict.</p></details>
 <details><summary>Research log</summary>${report.status_log.map((v) => `<p>${esc(v)}</p>`).join("")}</details></section></div></div>`;
}

function bindPerformance() {
  const b = backtest,
    el = document.querySelector("#history"),
    pts = b.equity_curve;
  if (!b.initial_cash || !pts || pts.length < 2) {
    el.textContent = "No historical samples available.";
    return;
  }
  const curves = ["strategy_equity", "benchmark_equity"].map((k) =>
    pts.map((p) => 100 * (p[k] / b.initial_cash - 1)),
  );
  const low = Math.min(0, ...curves.flat()),
    high = Math.max(0, ...curves.flat());
  const step = Math.max(1, Math.ceil((high - low) / 5)),
    base = Math.floor(low / step) * step,
    top = Math.max(base + step, Math.ceil(high / step) * step);
  const last = pts.length - 1,
    x = (j) => (100 * j) / last,
    y = (v) => (100 * (top - v)) / (top - base);
  const path = (curve) => curve.map((v, j) => `${x(j)},${y(v)}`).join(" ");
  const grid = Array.from(
    { length: 1 + (top - base) / step },
    (_, j) => top - j * step,
  );
  el.innerHTML = `<div class="reading"></div><div class="plot">
 ${grid.map((v) => `<span style="top:${y(v)}%">${v}%</span>`).join("")}
 <svg class="chart" aria-hidden="true" viewBox="0 0 100 100" preserveAspectRatio="none">
 <polygon fill="var(--series)" opacity=".065" points="0,100 ${path(curves[0])} 100,100"/>
 <polyline stroke="var(--benchmark)" points="${path(curves[1])}"/>
 <polyline stroke="var(--series)" points="${path(curves[0])}"/></svg>
 <div class="cursor"><i></i><i></i></div>
 <input type="range" aria-label="Inspect sampled returns by date" min="0" max="${last}" value="${last}"></div>
 <div class="dates">${[0, 0.25, 0.5, 0.75, 1].map((f) => `<span>${shortDate(pts[Math.round(last * f)].date)}</span>`).join("")}</div>
 <p>Sampled returns through ${shortDate(pts[last].date)}. Totals cover the full ${state.years}-year period.</p>`;
  const input = el.querySelector("input"),
    cursor = el.querySelector(".cursor");
  function inspect(j) {
    cursor.style.left = x(j) + "%";
    curves.forEach((c, i) => (cursor.children[i].style.top = y(c[j]) + "%"));
    const text = `${shortDate(pts[j].date)}   ·   Strategy ${signed(curves[0][j])}%   ·   ${b.benchmark} ${signed(curves[1][j])}%`;
    el.querySelector(".reading").textContent = text;
    input.setAttribute("aria-valuetext", text);
  }
  input.oninput = () => inspect(input.valueAsNumber);
  input.onpointermove = (e) => {
    if (e.pointerType === "mouse") {
      input.value = Math.round((last * e.offsetX) / input.clientWidth);
      inspect(input.valueAsNumber);
    }
  };
  inspect(last);
}
