# FinAgent 2.0 — Engineering Handoff & Teammate Onboarding Guide

**System:** FinAgent 2.0: Multi-Agent Financial Intelligence, Risk Evaluation & Algorithmic Backtesting Platform  
**Version:** `2.0.0`  
**Live Deployment:** https://rahulxdadwal.github.io/finAgent-2.0/
**API Docs (Swagger):** https://finagent-2-0.onrender.com/docs  
**Repository:** https://github.com/rahulxdadwal/finAgent-2.0  
**Test Status:** Run the current test suite (`pytest tests/ -v`)

---

## 1. Executive Summary & Live Deployment

FinAgent 2.0 is a multi-agent equity research, quantitative risk, machine learning directional forecasting, and algorithmic backtesting platform orchestrated with **LangGraph** and served through **FastAPI**.

- **Public demo and API:** GitHub Pages serves the cached demo. Fresh analyses use the Docker service on Render (`https://finagent-2-0.onrender.com`) configured via `Dockerfile` and `render.yaml`.
- **Zero-Key Out-of-the-Box Execution:** Works immediately without external LLM API keys using deterministic quantitative math, local trained ML artifacts (`models/sentiment_model.joblib`), SEC EDGAR US-GAAP XBRL parsing, `yfinance` market data, and cached reports for the watchlist.
- **Note on Render Free Tier:** The hosted service spins down after ~15 minutes of inactivity, so the first request after idle takes ~50 seconds to wake up.

---

## 2. End-to-End Architecture Flow

```text
User / Browser UI (src/api/static/index.html)
   │  POST /api/analyze  |  POST /api/backtest  |  GET /api/{fundamentals,risk,sentiment}/{ticker}
   ▼
FastAPI Gateway (src/api/main.py)
   │
   ▼
LangGraph StateGraph (src/graph/state_graph.py)
   ├──► FundamentalsAgent ──► SEC EDGAR XBRL + Hybrid RAG (BM25 + TF Cosine + Section Boost)
   ├──► MarketSentimentAgent ──► News Fetcher + Local ML Classifier + Exponential Time-Decay (t1/2 = 3d)
   └──► QuantitativeRiskAgent ──► VaR/CVaR/Sharpe/Beta + 60d Monte Carlo GBM + HistGradientBoosting Alpha
           │
           ▼
   BullAgent ◄──(Cyclic Adversarial Debate: rounds 1..N)──► BearAgent
           │  (when debate_round > max_debate_rounds)
           ▼
     ArbiterAgent ──► FinalRecommendation (Action, Allocation 0–25%, Confidence, Risks to Monitor)
           │
           ▼
   VectorBTBacktestEngine (src/backtest/backtest_engine.py) ──► Strategy vs. SPY Equity Curve
```

---

## 3. Codebase & Module Inventory

| Path | Role | What It Does |
| :--- | :--- | :--- |
| `config/settings.py` | Configuration | Pydantic `BaseSettings` reading `.env` (`LLM_PROVIDER`, `DEFAULT_RISK_FREE_RATE`, `MONTE_CARLO_SIMULATIONS`, `SEC_USER_AGENT`, cache paths). |
| `src/schemas/` | Data Contracts | Strict Pydantic models for `FinAgentState`, `FundamentalsReport`, `QuantRiskReport`, `SentimentReport`, `DebateTurn`, and `FinalRecommendation`. |
| `src/data_pipeline/sec_edgar.py` | SEC EDGAR Client | Maps tickers to 10-digit CIKs, fetches US-GAAP XBRL `companyfacts` JSON (cached in `.cache/sec_edgar/`), extracts Revenue YoY, EBITDA Margin, Debt/Equity, and FCF with SHA-256 citation chunk IDs. |
| `src/data_pipeline/hybrid_rag.py` | Hybrid Retrieval | Combines `BM25Okapi` sparse scoring, term-frequency cosine similarity, and section domain boosts over ticker filing chunks. |
| `src/data_pipeline/market_data.py` | Market Data | Fetches daily OHLCV via `yfinance` with Parquet caching (`.cache/market_data/`) and deterministic GBM synthetic fallback. |
| `src/data_pipeline/news_fetcher.py` | News Stream | Ingests recent headlines via `yfinance` with timestamp normalization and realistic fallback headlines. |
| `src/nlp/finbert_sentiment.py` | Sentiment Engine | Loads `models/sentiment_model.joblib` (with HuggingFace FinBERT / keyword dictionary fallbacks) and applies exponential time-decay $w_i = \exp(-\lambda \Delta t_i)$ with 3-day half-life. |
| `src/ml/preprocess_sentiment_data.py` | NLP Data Prep | Cleans, deduplicates, and stratifies `zeroshot/twitter-financial-news-sentiment` (11,638 clean samples -> 70% train / 15% val / 15% test). |
| `src/ml/train_sentiment_model.py` | NLP Training | Trains TF-IDF (1–2 n-grams, 6,000 features) + Balanced Logistic Regression (`C=2.5`) achieving **77.21% test accuracy** and **0.7031 macro F1**. |
| `src/ml/alpha_model.py` | Quant ML | Engineers 10 technical features (SMA 10/50 ratio, 20d distance, 1d/5d/21d returns, RSI-14, MACD diff, Bollinger %B, 21d vol, volume ratio) and trains `HistGradientBoostingClassifier` with `TimeSeriesSplit(n_splits=3)`. |
| `src/risk/risk_engine.py` | Risk & Monte Carlo | Computes 1-day 95% Historical & Parametric VaR, CVaR, Sharpe, Sortino, Max Drawdown, Beta & Correlation vs. SPY, and 1,000 60-day GBM paths. |
| `src/agents/` | LangGraph Nodes | Six modular nodes: `FundamentalsAgent`, `MarketSentimentAgent`, `QuantitativeRiskAgent`, `BullAgent`, `BearAgent`, and `ArbiterAgent`. |
| `src/graph/state_graph.py` | Orchestration | Compiles parallel fan-out, cyclic Bull/Bear conditional routing (`should_continue_debate`), and Arbiter termination via `run_finagent_pipeline()`. |
| `src/backtest/backtest_engine.py` | Backtesting | Runs Dual-MA (`10/40`) + RSI (`14`) crossover backtest in `vectorbt` (10 bps fees) against `SPY`, with a pure NumPy/Pandas fallback. |
| `src/api/main.py` | FastAPI Server | Exposes `/health`, `/`, `/api/analyze`, `/api/fundamentals/{ticker}`, `/api/risk/{ticker}`, `/api/sentiment/{ticker}`, and `/api/backtest`. |
| `src/api/static/index.html` | Multi-Page UI | Editorial light-mode dashboard (`#console` minimal home + dedicated `#debate-risk`, `#filings-nlp`, `#validation`, and `#architecture` pages via hash routing). |
| `tests/` | Test Suite | 13 automated tests covering API endpoints, LangGraph pipeline, risk engine, sentiment decay, and VectorBT backtesting. |
| `Dockerfile`, `render.yaml`, `requirements.txt` | Deployment | Containerized Render Blueprint setup serving FastAPI + UI on `0.0.0.0:$PORT`. |

---

## 4. Quantitative & ML Implementation Details

### 4.1 Sentiment Classifier (`models/sentiment_model.joblib`)
- **Dataset:** `zeroshot/twitter-financial-news-sentiment` cleaned from 11,931 raw rows to **11,638** unique samples (`Neutral`: 64.57%, `Bullish`: 20.30%, `Bearish`: 15.12%).
- **Pipeline:** `TfidfVectorizer(max_features=6000, ngram_range=(1, 2), sublinear_tf=True, stop_words="english")` + `LogisticRegression(C=2.5, class_weight="balanced")`.
- **Evaluation (`models/sentiment_eval_summary.json`):** Test Accuracy = **77.21%**, Macro F1 = **0.7031**, Weighted F1 = **0.7767** across 1,746 unseen test rows.
- **Time-Decay Weighting:** $\lambda = \ln(2) / 3.0$, $w_i = \text{clip}(\exp(-\lambda \cdot \Delta t_i), 0.05, 1.0)$.

### 4.2 Quantitative Risk & GBM Simulation (`src/risk/risk_engine.py`)
- **Risk-Free Rate:** `4.5%` annual (`DEFAULT_RISK_FREE_RATE=0.045`).
- **Tail Risk:** 1-day 95% Historical VaR, Parametric Normal VaR, and Expected Shortfall ($\text{CVaR}_{95}$).
- **GBM Simulation:** 1,000 paths over 60 trading days ($dt = 1/252$), reporting 5th, 25th, 50th, 75th, and 95th terminal percentiles plus probability of positive return.

### 4.3 Multi-Page Editorial Dashboard (`src/api/static/index.html`)
- **Minimalistic Homepage (`#console`):** Ticker presets (`AAPL`, `NVDA`, `MSFT`, `TSLA`, `AMZN`, `GOOGL`), pipeline controls, Executive Arbiter Verdict (Action pill, Allocation %, Confidence %, Bull-vs-Bear conviction spectrum bar, Bull/Bear briefs), and 4 click-through portal cards.
- **Separate Pages:**
  - `#debate-risk`: Full Bull vs. Bear turn transcript + 60-day Monte Carlo chart & SPY covariance table.
  - `#filings-nlp`: SEC EDGAR XBRL table with SHA-256 citation IDs + time-decay news feed.
  - `#validation`: VectorBT equity curve vs. SPY + LangGraph execution trace log.
  - `#architecture`: Standalone System Architecture Pillars & 4-stage pipeline view.

---

## 5. Local Setup, Commands & Testing

```bash
# 1. Start the FastAPI server & Web Console locally
.venv/bin/python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload

# 2. Run the full test suite (13 tests)
.venv/bin/pytest tests/ -v

# 3. Run the LangGraph pipeline directly from Python
.venv/bin/python -c "
from src.graph.state_graph import run_finagent_pipeline
state = run_finagent_pipeline('NVDA', horizon='12m', risk_profile='Aggressive', max_debate_rounds=2)
v = state['final_verdict']
print(v.action, v.target_allocation_pct, v.confidence_score)
"

# 4. Run Docker container locally
docker build -t finagent-2-0 .
docker run -p 8000:8000 finagent-2-0
```

---

## 6. Known Limitations & Next Engineering Steps (For Teammates)

1. **Live LLM Synthesis (`config/settings.py`):** `LLM_PROVIDER` defaults to `"mock"`. While `GEMINI_API_KEY` and `OPENAI_API_KEY` settings exist, `BullAgent`, `BearAgent`, and `ArbiterAgent` currently use deterministic template logic and rule-based scoring; wiring live Gemini/OpenAI structured calls is the main remaining feature upgrade.
2. **Full-Filing Vector RAG (`src/data_pipeline/hybrid_rag.py`):** Currently indexes 5 summary chunks generated from XBRL facts per ticker rather than full HTML/PDF 10-K text stored in ChromaDB/Qdrant.
3. **Backtest Fallback & Strategy Switching (`src/backtest/backtest_engine.py`):** `vectorbt` runs in production and `.venv`. Note that the emergency `_run_native_backtest` fallback uses simplified placeholder ratios, and `strategy_type` on `/api/backtest` currently routes to the Dual-MA + RSI rule.
4. **Retraining Data:** Stratified splits live under `data/sentiment/splits/`. Raw/intermediate CSVs can be regenerated anytime by running `.venv/bin/python -m src.ml.preprocess_sentiment_data`.
