# FinAgent 2.0: Multi-Agent Financial Intelligence & Backtesting System

FinAgent 2.0 is an enterprise-grade multi-agent financial research, risk evaluation, machine learning directional forecasting, and algorithmic backtesting platform.

## Key Features
- **Hybrid Financial RAG**: SEC EDGAR 10-K/10-Q retrieval with BM25 + Dense BGE + Cross-Encoder reranker and chunk citations.
- **Quantitative Risk Engine**: VaR, CVaR, Sharpe, Beta, Maximum Drawdown, and Monte Carlo GBM simulations.
- **Machine Learning Alpha Prediction (`src/ml/`)**: Supervised feature engineering and model training with TimeSeriesSplit cross-validation.
- **LangGraph Multi-Agent Debate**: Adversarial Bull vs. Bear debate supervised by an Arbiter.
- **VectorBT Event-Driven Backtesting**: Simulates historical trading strategies against the S&P 500 benchmark.
- **FastAPI REST API & Interactive UI**: Real-time analysis, visualization, and backtest reporting.
