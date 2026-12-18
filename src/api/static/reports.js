const steps = [
  [
    "Collect evidence",
    "SEC financial statements supply fundamental metrics. News coverage provides a separate sentiment signal.",
  ],
  [
    "Estimate risk",
    "The risk model measures historical losses and simulates 1,000 possible 60-day paths.",
  ],
  [
    "Compare arguments",
    "Bull and bear analysts challenge one another’s assumptions across the selected number of rounds.",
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
  if (page === "filings") ({ left, right, title, eyebrow, lead } = filings());
  if (page === "backtest")
    ({ left, right, title, eyebrow, lead } = performanceView());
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
function filings() {
  const f = report.fundamentals,
    s = report.sentiment;
  const left =
    "<h2>Financial statements</h2>" +
    [f.revenue_growth, f.ebitda_margin, f.debt_to_equity, f.free_cash_flow]
      .map((m) => {
        const c = m.citation,
          val =
            m.unit === "USD"
              ? new Intl.NumberFormat("en-US", {
                  style: "currency",
                  currency: "USD",
                  notation: "compact",
                }).format(m.value)
              : m.value +
                (m.unit === "percentage"
                  ? "%"
                  : m.unit === "ratio"
                    ? "×"
                    : " " + m.unit);
        return (
          "<details><summary>" +
          esc(m.name) +
          " · " +
          esc(val) +
          "</summary><p>" +
          [
            c.filing_type,
            c.fiscal_period,
            c.section,
            c.verbatim_excerpt,
            c.chunk_id,
          ]
            .map(esc)
            .join("<br>") +
          "</p></details>"
        );
      })
      .join("");
  const right =
    "<h2>News sentiment</h2>" +
    rows([
      ["Signal", esc(s.sentiment_label)],
      ["Score", s.composite_sentiment_score],
      ["Bullish", s.bullish_percentage + "%"],
      ["Neutral", s.neutral_percentage + "%"],
      ["Bearish", s.bearish_percentage + "%"],
    ]) +
    s.sample_news
      .map(
        (x) =>
          "<h3>" +
          esc(x.headline) +
          "</h3><p>" +
          esc(x.source) +
          " · " +
          x.sentiment_score +
          " · Weight " +
          Math.round(x.time_decay_weight * 100) +
          "%</p>",
      )
      .join("");
  return {
    left,
    right,
    title: "Annual results " + esc(f.fiscal_year),
    eyebrow: "Filings · " + esc(f.fiscal_year),
    lead: esc(f.valuation_commentary),
  };
}
function performanceView() {
  const b = backtest,
    pts = b.equity_curve;
  const series = (k) => pts.map((pt) => pt[k]),
    x = series("strategy_equity"),
    y = series("benchmark_equity");
  const lo = Math.min(...x, ...y),
    hi = Math.max(...x, ...y);
  const line = (d, color) =>
    '<polyline stroke="' +
    color +
    '" stroke-width="1.8" vector-effect="non-scaling-stroke" fill="none" points="' +
    d
      .map(
        (v, j) =>
          (240 * j) / (d.length - 1 || 1) +
          "," +
          (95 - (90 * (v - lo)) / (hi - lo || 1)),
      )
      .join(" ") +
    '"/>';
  const left =
    '<div class="between"><div class="legend"><b>Strategy ' +
    b.total_return_pct +
    "%</b>SPY " +
    b.benchmark_return_pct +
    '%</div><select aria-label="Period" onchange="location.href=this.value">' +
    [1, 2, 5]
      .map(
        (k) =>
          '<option value="' +
          url(page, { years: k }) +
          '" ' +
          (k == state.years ? "selected" : "") +
          ">" +
          k +
          "Y</option>",
      )
      .join("") +
    '</select></div><svg class="chart" viewBox="0 0 240 100" preserveAspectRatio="none">' +
    line(y, "var(--benchmark)") +
    line(x, "var(--series)") +
    '</svg><div class="between">' +
    esc(pts[0]?.date) +
    "<span>" +
    esc(pts.at(-1)?.date) +
    "</span></div>";
  const right =
    "<h2>Performance</h2>" +
    rows([
      ["Sharpe ratio", b.sharpe_ratio],
      ["Maximum drawdown", b.max_drawdown_pct + "%"],
      ["Trades", b.total_trades],
      ["Win rate", b.win_rate_pct + "%"],
    ]) +
    "<details><summary>Analysis trace</summary>" +
    report.status_log.map((s) => "<p>" + esc(s) + "</p>").join("") +
    "</details>";
  return {
    left,
    right,
    title: "Strategy returns",
    eyebrow: "Backtest & trace",
    lead:
      esc(b.strategy_name) +
      " versus SPY. The strategy runs independently of the model verdict.",
  };
}
