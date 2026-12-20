# FinAgent 2.0: Multi-Agent Financial Intelligence & Backtesting System

FinAgent 2.0 is a multi-agent financial research, quantitative risk evaluation, machine learning directional forecasting, and algorithmic backtesting platform orchestrated with **LangGraph** and served via **FastAPI**.

## Live Deployment

- **[Live FinAgent 2.0 demo](https://rahulxdadwal.github.io/finAgent-2.0/)** opens in light or dark mode with cached reports. Use the sun or moon in the header to switch.
- **API-backed console:** https://finagent-2-0.onrender.com
- **Interactive API Docs (Swagger):** https://finagent-2-0.onrender.com/docs
- **Health Check Endpoint:** https://finagent-2-0.onrender.com/health
- **GitHub Repository:** https://github.com/rahulxdadwal/finAgent-2.0

> **Note:** Hosted on Render's free tier; if the service has been idle, the first request may take ~50 seconds to wake up.

## Key Features

- **SEC EDGAR XBRL & Hybrid RAG:** Automated CIK resolution and 10-K GAAP metric extraction with SHA-256 citation chunk IDs and BM25 + semantic reranking.
- **Quantitative Risk Engine:** Historical & parametric 95% VaR, CVaR (Expected Shortfall), Sharpe, Sortino, Beta vs. SPY, Maximum Drawdown, and 60-day Monte Carlo GBM simulations.
- **ML Alpha & Sentiment Pipelines:** `TimeSeriesSplit` `HistGradientBoostingClassifier` for 5-day directional signals (`src/ml/alpha_model.py`) plus TF-IDF + Logistic Regression sentiment scoring with exponential time-decay weighting (`src/nlp/finbert_sentiment.py`).
- **LangGraph Adversarial Debate:** Parallel analysis nodes feeding a cyclic Bull vs. Bear debate supervised by an Arbiter for target portfolio allocation sizing.
- **Backtesting:** The API uses a lightweight single-asset simulator checked against VectorBT. Historical Dual-MA + RSI crossover strategy benchmarked against the S&P 500 (`SPY`) with equity curves.
- **Research console:** Inspect the model verdict alongside an interactive 60-day return distribution. Open **Debate & risk**, **Filings**, **Backtest**, or **System** for details.

## Using the console

Search by company name or ticker in the [SEC listing directory](https://www.sec.gov/files/company_tickers_exchange.json). The bundled directory contains listing metadata only. To refresh it, run `python -m scripts.update_issuers` from the project root and rebuild the site. Search results do not guarantee coverage. On-demand reports require comparable US GAAP annual revenue, cash flow and capital expenditure data, plus price history. EBITDA margin and leverage can be unavailable. The server reuses price data for up to an hour and filing facts for a day.

The six watchlist symbols open dated reports with a 12-month horizon, moderate risk and two debate rounds. Watchlist charts and the one-, two- and five-year demo backtests are also snapshots. No running backend is needed to explore them. Fresh requests use Render on GitHub Pages and the local API when served by FastAPI. If the API fails, the console labels the fallback or offers the default demo for custom settings.

Snapshots are updated manually. With the local API running on port 8000, run `python scripts/cache_reports.py 8000` to refresh from the backend. Review the public data and run `python -m pytest -q`. Use `python scripts/build_demo.py build/site` with an empty destination and publish only the contents of that directory at the root of the `gh-pages` branch.

Press **⌘K** or **Ctrl+K** to search for a company or enter a ticker. Choose a horizon, risk profile and debate length, then select **Run fresh analysis**. The browser reuses the latest matching report for up to ten minutes within the same tab. Run analysis again to bypass that browser cache.

Drag the timeline or press Play to inspect the forecast. Each ridge shows the relative density of simulated returns on one day, normalized to that day's peak. Use the chart menu to switch to individual paths. The backtest evaluates an independent trading strategy.

The default Render configuration uses a mock provider. The debate uses rules. The 60-day forecast is simulated. Missing historical prices stop analysis, and missing headlines are disclosed. Check the source below the report before interpreting results. The watchlist shows changes between the last two available closes. Hover a symbol to see the source and date.

## Run Locally

```bash
# 1. Start the FastAPI server & web UI
.venv/bin/python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload

# 2. Run the test suite
.venv/bin/pytest tests/ -v
```

Open `http://localhost:8000` for the web console or `http://localhost:8000/docs` for Swagger API docs.

## Deployment (Render Blueprint / Docker)

Deployment is configured via `render.yaml` and `Dockerfile`:

```bash
docker build -t finagent-2-0 .
docker run -p 8000:8000 finagent-2-0
```
