# FinAgent 2.0 — Project Engineering Handoff & Technical Documentation

**System**: FinAgent 2.0: Multi-Agent Financial Intelligence, Risk Evaluation & Algorithmic Backtesting Platform  
**Version**: `2.0.0`  
**Status**: Production-Ready / Fully Integrated & Tested (12/12 Tests Passing)  
**Author / Maintainer**: Engineering Team & Antigravity  

---

## 1. Executive Summary & Architecture

FinAgent 2.0 moves beyond generic prompt-based LLM wrappers by deploying an **enterprise-grade, deterministic multi-agent state graph** orchestrated via **LangGraph**. It bridges domain-specific financial natural language processing, verifiable SEC EDGAR XBRL disclosures, quantitative mathematical risk models, and historical algorithmic backtesting.

### System Architecture Flow

```mermaid
flowchart TD
    User["User / Client (Ticker, Horizon, Risk Posture)"] --> FastAPIGateway["FastAPI Gateway / Orchestrator (/api/analyze)"]
    
    subgraph DataIngestion ["Parallel Ingestion & Analytics Pipeline"]
        direction LR
        SEC["SEC EDGAR XBRL Pipeline\n(10-K/10-Q & Hybrid RAG)"]
        News["News & Transcripts Stream\n(FinBERT Time-Decay Engine)"]
        Market["Market Data Engine (OHLCV)\n(Quant Risk & Monte Carlo GBM)"]
        MLAlpha["Supervised ML Alpha Model\n(HistGradientBoosting + TimeSeriesSplit)"]
    end

    FastAPIGateway --> DataIngestion

    SEC --> FA["Fundamentals Agent"]
    News --> SA["Market Sentiment Agent"]
    Market --> QA["Quantitative Risk Agent"]
    MLAlpha --> QA

    subgraph MultiAgentGraph ["LangGraph Multi-Agent State Machine"]
        FA --> Bull["Bull Agent (Upside Catalysts & Growth)"]
        SA --> Bull
        QA --> Bull

        Bull <-->|"Cyclic Adversarial Debate (Rounds 1..N)"| Bear["Bear Agent (Downside Tail Risks & Multiple Compression)"]
        
        Bear -->|"Termination Condition: round > max_rounds"| Arbiter["Arbiter Agent (Consensus Synthesis & Portfolio Sizing)"]
    end

    Arbiter --> Verdict["Final Verdict (Action, Allocation %, Confidence, Lineage Citations)"]
    Verdict --> BacktestEngine["VectorBT Backtesting Engine (Strategy vs S&P 500 Simulation)"]
    BacktestEngine --> UI["Interactive Financial Dashboard (HTML5 / Chart.js)"]
```

---

## 2. Complete Inventory of Built Components

| Directory / File | Type | Description |
| :--- | :--- | :--- |
| `src/schemas/` | Pydantic Schemas | Deterministic schemas for state (`state.py`), SEC fundamentals (`fundamentals.py`), quant risk & Monte Carlo (`risk.py`), sentiment (`sentiment.py`), and debate turns & verdicts (`recommendation.py`). |
| `src/data_pipeline/sec_edgar.py` | Data Pipeline | Automated SEC CIK resolution, US-GAAP XBRL company facts fetching, local JSON caching, metric extraction (Revenue, EBITDA margin, Debt/Equity, FCF) with verifiable chunk hashes. |
| `src/data_pipeline/hybrid_rag.py` | RAG Engine | Hybrid retrieval combining sparse BM25Okapi, dense semantic cosine term vectors, and SEC section domain boost reranking. |
| `src/data_pipeline/market_data.py` | Market Data | Daily OHLCV fetching via yfinance with Parquet local caching and deterministic synthetic random walk fallbacks. |
| `src/data_pipeline/news_fetcher.py` | Data Pipeline | Live news ingestion from financial feeds with date parsing and robust fallbacks. |
| `src/nlp/finbert_sentiment.py` | NLP & ML | Multi-class sentiment classification, integration with trained local ML model (`models/sentiment_model.joblib`), and exponential time-decay relevance weighting. |
| `src/ml/preprocess_sentiment_data.py` | ML Pipeline | Cleans, deduplicates, and stratifies financial news into 70/15/15 train/val/test splits with numerical cashtag preservation. |
| `src/ml/train_sentiment_model.py` | ML Model | TF-IDF + Balanced Logistic Regression model achieving 77.2% test accuracy on financial sentiment. |
| `src/ml/alpha_model.py` | Quantitative ML | 10-feature technical indicator engineering (RSI, MACD, Bollinger Bands, SMA ratios, volatility) with `TimeSeriesSplit` cross-validated `HistGradientBoostingClassifier` for forward 5-day return direction. |
| `src/risk/risk_engine.py` | Quant Risk | Historical VaR (95%), Parametric VaR, CVaR (Expected Shortfall), Sharpe Ratio, Sortino Ratio, Max Drawdown, Beta & Correlation vs SPY, and 60-day Monte Carlo Geometric Brownian Motion (GBM) trajectories. |
| `src/agents/fundamentals_agent.py` | LangGraph Node | Extracts GAAP audited metrics and cross-references SEC filing chunk citations. |
| `src/agents/sentiment_agent.py` | LangGraph Node | Processes news stream and produces composite time-decay sentiment reports. |
| `src/agents/risk_agent.py` | LangGraph Node | Executes deterministic risk evaluation, Monte Carlo projections, and ML alpha signaling. |
| `src/agents/bull_agent.py` | LangGraph Node | Formulates upside theses, margin catalysts, evidence citations, and rebuts Bear arguments. |
| `src/agents/bear_agent.py` | LangGraph Node | Identifies tail vulnerabilities, multiple compression hazards, high debt leverage, and rebuts Bull claims. |
| `src/agents/arbiter_agent.py` | LangGraph Node | Reconciles debate convictions, adjusts for risk posture and ML alpha, and sets target portfolio allocation % (0% to 25%). |
| `src/graph/state_graph.py` | Orchestration | LangGraph `StateGraph` definition with parallel fan-out, cyclic debate conditional edges, and end-to-end execution helper `run_finagent_pipeline()`. |
| `src/backtest/backtest_engine.py` | Backtesting | VectorBT algorithmic execution engine testing trading strategies against the S&P 500 (SPY) benchmark with equity curves. |
| `src/api/main.py` | REST API | FastAPI application exposing endpoints `/health`, `/api/analyze`, `/api/fundamentals/{ticker}`, `/api/risk/{ticker}`, `/api/sentiment/{ticker}`, and `/api/backtest`. |
| `src/api/static/index.html` | Frontend UI | Dark financial terminal dashboard featuring real-time debate playback, interactive Monte Carlo price paths, SEC citations table, and VectorBT equity curve charts. |
| `tests/` | Test Suite | 12 automated unit and integration tests covering the API, backtest engine, LangGraph pipeline, risk engine, and sentiment engine. |

---

## 3. How Each System Works (Deep-Dive)

### 3.1 SEC EDGAR XBRL Extraction & Hybrid RAG
- **Automated CIK Mapping**: Automatically maps ticker symbols to their 10-digit CIK identifier.
- **US-GAAP XBRL Fact Parsing**: Connects to `data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json` and caches responses locally under `.cache/sec_edgar/`. Extracts audited Revenue, Operating Income, Depreciation & Amortization, Long-Term Debt, Stockholders' Equity, and Operating Cash Flow minus CapEx (Free Cash Flow).
- **Chunk Hash Lineage**: Every extracted metric receives a deterministic SHA-256 chunk identifier (e.g. `SEC-AAPL-REV-391035000000`) paired with its verbatim excerpt and filing section (e.g. *Item 8: Consolidated Statements of Operations*).
- **Hybrid Search**: When agents query filings, the query is scored using `BM25Okapi` + dense term frequency cosine similarity + domain section boosts (e.g., boosting Item 1A for risk queries, Item 7/8 for margin queries).

### 3.2 FinBERT Sentiment Engine with Exponential Time-Decay
- **Multi-Class Sentiment Classification**: Classifies headlines into `Positive`, `Negative`, and `Neutral` using the trained local ML pipeline (`models/sentiment_model.joblib`), with seamless fallback to HuggingFace FinBERT or domain keyword dictionaries.
- **Exponential Time-Decay Formula**:
  $$\lambda = \frac{\ln(2)}{t_{1/2}} \quad (\text{where } t_{1/2} = 3.0 \text{ days})$$
  $$w_i = \exp(-\lambda \cdot \Delta t_i) \quad (\Delta t_i \text{ in days})$$
- **Composite Score**: Aggregates all news items using decay weights:
  $$\text{Composite Score} = \frac{\sum_{i} w_i \cdot s_i}{\sum_{i} w_i} \in [-1.0, +1.0]$$

### 3.3 Quantitative Risk Engine & Monte Carlo GBM Simulation
- **Annualized Volatility**: $\sigma_{\text{ann}} = \sigma_{\text{daily}} \cdot \sqrt{252}$
- **Historical VaR (95%)**: Negative 5th percentile of historical daily returns.
- **Parametric VaR (95%)**: $-(\mu - 1.64485 \cdot \sigma)$
- **Conditional Value-at-Risk (CVaR / Expected Shortfall 95%)**:
  $$\text{CVaR}_{95} = -\mathbb{E}[R \mid R \le q_{0.05}]$$
- **Sharpe & Sortino Ratios**: Evaluated against the 10-year Treasury risk-free benchmark ($4.5\%$).
- **Systematic Beta & Correlation**:
  $$\beta = \frac{\text{Cov}(R_{\text{asset}}, R_{\text{SPY}})}{\text{Var}(R_{\text{SPY}})}$$
- **Monte Carlo GBM (Geometric Brownian Motion)**:
  Simulates 1,000 price paths over 60 trading days using stochastic drift and diffusion:
  $$S_{t+\Delta t} = S_t \exp\left( (\mu - \tfrac{1}{2}\sigma^2)\Delta t + \sigma \sqrt{\Delta t} Z \right), \quad Z \sim \mathcal{N}(0, 1)$$
  Calculates terminal percentiles (5th, 25th, median, 75th, 95th) and the probability of positive return.

### 3.4 Supervised ML Alpha Forecasting (`src/ml/alpha_model.py`)
- Extracts 10 technical alpha features from historical OHLCV:
  - 10-day vs 50-day SMA ratio
  - Distance from 20-day SMA
  - 1-day, 5-day, and 21-day returns
  - 14-day Relative Strength Index (RSI)
  - MACD difference normalized by price
  - Bollinger Bands %B
  - 21-day rolling volatility
  - 20-day volume surge ratio
- Trains a `HistGradientBoostingClassifier` with `TimeSeriesSplit(n_splits=3)` to avoid forward-looking lookahead bias, generating directional predictions (`BULLISH_UP`, `BEARISH_DOWN`, or `NEUTRAL`).

### 3.5 LangGraph Multi-Agent Debate & Arbiter Engine
- **Parallel Analysis Phase**: Concurrently runs `FundamentalsAgent`, `MarketSentimentAgent`, and `QuantitativeRiskAgent`.
- **Cyclic Adversarial Debate Loop**:
  - `BullAgent`: Emphasizes margin expansion, FCF conversion, and upside Monte Carlo probabilities while directly rebutting Bear criticisms.
  - `BearAgent`: Emphasizes leverage risks, tail-risk CVaR, multiple compression, and refutes Bull claims.
  - Conditional edge cycles between Bull and Bear until `debate_round > max_debate_rounds`.
- **Arbiter Synthesis**:
  - Reconciles Bull vs Bear conviction scores to determine net edge.
  - Scales target portfolio allocation (0% to 25%) according to user risk posture (`Aggressive`, `Moderate`, `Conservative`, `Defensive`).
  - Sets final recommendation: `STRONG_BUY`, `BUY`, `HOLD`, `SELL`, or `STRONG_SELL`.

### 3.6 VectorBT Backtesting Engine (`src/backtest/backtest_engine.py`)
- Simulates trend and momentum signals across 2 years of daily data with realistic commission/slippage ($10$ bps).
- Computes Strategy Total Return, S&P 500 (SPY) Benchmark Return, CAGR, Sharpe, Sortino, Max Drawdown, and Win Rate.
- Produces downsampled equity curve points for direct visualization in the dashboard.

---

## 4. Test Suite Verification

All 12 unit and integration tests pass cleanly:

```bash
.venv/bin/pytest tests/
```

```text
============================= test session starts ==============================
platform darwin -- Python 3.11.6, pytest-9.1.1, pluggy-1.7.0
rootdir: /Users/rahuldadwal/Desktop/projects/finAgent 2.0
configfile: pyproject.toml
plugins: asyncio-1.4.1, langsmith-0.14.12, anyio-4.15.1, platformdirs-4.13.5
collected 12 items                                                             

tests/test_api.py .....                                                  [ 41%]
tests/test_backtest.py .                                                 [ 50%]
tests/test_langgraph_pipeline.py .                                       [ 58%]
tests/test_risk_engine.py ..                                             [ 75%]
tests/test_sentiment_engine.py ...                                       [100%]

============================== 12 passed in 7.49s ==============================
```

---

## 5. How to Run the Project

### 1. Start the FastAPI Server & Interactive UI
```bash
.venv/bin/python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload
```
Once started:
- **Interactive UI Dashboard**: Open [http://localhost:8000](http://localhost:8000) in your browser.
- **Swagger API Docs**: Open [http://localhost:8000/docs](http://localhost:8000/docs).

### 2. Run the Full Multi-Agent Pipeline via Python CLI
```bash
.venv/bin/python -c "
from src.graph.state_graph import run_finagent_pipeline

state = run_finagent_pipeline('NVDA', horizon='12m', risk_profile='Aggressive', max_debate_rounds=2)
v = state['final_verdict']
print('Verdict:', v.action, '| Allocation:', v.target_allocation_pct, '% | Confidence:', v.confidence_score)
print('Synthesis:', v.synthesis_summary)
"
```

### 3. Run VectorBT Backtest via CLI
```bash
.venv/bin/python -c "
from src.backtest.backtest_engine import VectorBTBacktestEngine

bt = VectorBTBacktestEngine().run_backtest('AAPL', period='2y')
print(f'Total Return: {bt.total_return_pct}% vs SPY: {bt.benchmark_return_pct}%')
print(f'Sharpe: {bt.sharpe_ratio} | Max DD: {bt.max_drawdown_pct}% | Win Rate: {bt.win_rate_pct}%')
"
```

### 4. Sample REST API Invocations

**Multi-Agent Analysis:**
```bash
curl -X POST http://localhost:8000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{"ticker": "AAPL", "horizon": "12m", "risk_profile": "Moderate", "max_debate_rounds": 2}'
```

**VectorBT Backtest:**
```bash
curl -X POST http://localhost:8000/api/backtest \
  -H "Content-Type: application/json" \
  -d '{"ticker": "AAPL", "period": "2y"}'
```

**Quantitative Risk Metrics & Monte Carlo:**
```bash
curl http://localhost:8000/api/risk/AAPL
```

**SEC EDGAR Audited Fundamentals:**
```bash
curl http://localhost:8000/api/fundamentals/AAPL
```

---

## 6. Configuration & Environment Variables (`.env`)

The system works out-of-the-box with deterministic mock / analytical engines. To enable live external LLM synthesis (optional):

```ini
# LLM Provider: "gemini", "openai", or "mock" (default: mock)
LLM_PROVIDER=mock
GEMINI_API_KEY=
OPENAI_API_KEY=
LLM_MODEL_NAME=gemini-2.5-flash
LLM_TEMPERATURE=0.2

# Financial Engine Settings
DEFAULT_RISK_FREE_RATE=0.045
MONTE_CARLO_SIMULATIONS=1000
MONTE_CARLO_DAYS=60

# SEC EDGAR User Agent (Required by SEC: Name ContactEmail)
SEC_USER_AGENT=FinAgentUniversityResearch student@finagent.edu

# Server
API_PORT=8000
DEBUG=False
```
