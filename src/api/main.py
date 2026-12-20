"""FastAPI REST API Gateway & Application Server for FinAgent 2.0."""

import logging
from pathlib import Path
from typing import Any, Literal
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from config.settings import settings
from src.backtest.backtest_engine import BacktestResult, SingleAssetBacktestEngine
from src.data_pipeline.news_fetcher import FinancialNewsFetcher
from src.data_pipeline.sec_edgar import SECFilingFetcher, issuers
from src.graph.state_graph import run_finagent_pipeline
from src.nlp.finbert_sentiment import FinBERTSentimentEngine
from src.risk.risk_engine import QuantitativeRiskEngine
from src.schemas.fundamentals import FundamentalsReport
from src.schemas.risk import QuantRiskReport
from src.schemas.sentiment import SentimentReport

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="Enterprise-grade Multi-Agent Financial Research, Risk Evaluation, and Algorithmic Backtesting Platform."
)

app.add_middleware(GZipMiddleware, minimum_size=4096)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static directory setup
STATIC_DIR = Path(__file__).parent / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# Shared singletons
sec_fetcher = SECFilingFetcher()
news_fetcher = FinancialNewsFetcher()
sentiment_engine = FinBERTSentimentEngine()
risk_engine = QuantitativeRiskEngine()
backtest_engine = SingleAssetBacktestEngine()


class AnalysisRequest(BaseModel):
    ticker: str = Field(default="AAPL", pattern=r"^[a-zA-Z][a-zA-Z0-9.-]{0,9}$", description="Stock ticker symbol")
    horizon: str = Field(default="12m", description="Investment horizon (e.g. 3m, 6m, 12m, 24m)")
    risk_profile: Literal["Aggressive", "Moderate", "Conservative", "Defensive"] = Field(
        default="Moderate", description="User portfolio risk profile"
    )
    max_debate_rounds: int = Field(default=2, ge=1, le=5, description="Number of Bull vs Bear debate rounds")


class BacktestRequest(BaseModel):
    ticker: str = Field(default="AAPL", pattern=r"^[a-zA-Z][a-zA-Z0-9.-]{0,9}$", description="Stock ticker symbol")
    period: Literal["1y", "2y", "5y"] = Field(default="2y", description="Historical lookback period (e.g. 1y, 2y, 5y)")
    strategy_type: str = Field(default="agent_momentum_trend", description="Trading strategy rule name")


@app.get("/health")
def health_check() -> dict[str, Any]:
    """Health check and system telemetry."""
    return {
        "status": "healthy",
        "app_name": settings.APP_NAME,
        "version": settings.VERSION,
        "llm_provider": settings.LLM_PROVIDER,
        "models_loaded": {
            "sentiment_classifier": Path("models/sentiment_model.joblib").exists(),
            "backtest": "single_asset",
            "langgraph": True
        }
    }


@app.get("/")
def serve_dashboard():
    """Serve interactive web dashboard."""
    index_file = STATIC_DIR / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return {"message": "FinAgent 2.0 API is running. UI dashboard at /static/index.html"}


@app.post("/api/analyze")
def run_analysis(req: AnalysisRequest) -> dict[str, Any]:
    """Execute full LangGraph multi-agent financial research & adversarial debate pipeline."""
    try:
        final_state = run_finagent_pipeline(
            ticker=req.ticker,
            horizon=req.horizon,
            risk_profile=req.risk_profile,
            max_debate_rounds=req.max_debate_rounds
        )
        return {
            "status": "success",
            "ticker": final_state["ticker"],
            "horizon": final_state["horizon"],
            "risk_profile": final_state["risk_profile"],
            "fundamentals": final_state["fundamentals"],
            "risk_metrics": final_state["risk_metrics"],
            "sentiment": final_state["sentiment"],
            "ml_direction_signal": final_state["ml_direction_signal"],
            "debate_history": final_state["debate_history"],
            "final_verdict": final_state["final_verdict"],
            "status_log": final_state["status_log"]
        }
    except ValueError as exc:
        reason = str(exc)
        if reason.startswith(("No annual", "No matching", "Missing comparable", "No SEC issuer")):
            raise HTTPException(422, "Comparable annual US filing data is unavailable for this symbol.") from exc
        raise HTTPException(503, "Required financial or price data is unavailable. Try again later.") from exc
    except Exception as e:
        logger.error(f"Analysis failed for {req.ticker}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/fundamentals/{ticker}", response_model=FundamentalsReport)
def get_fundamentals(ticker: str):
    """Retrieve SEC EDGAR audited fundamental metrics with chunk citation lineage."""
    try:
        return sec_fetcher.extract_fundamental_metrics(ticker.upper())
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Fundamentals error: {e}")


@app.get("/api/risk/{ticker}", response_model=QuantRiskReport)
def get_risk_metrics(ticker: str):
    """Retrieve quantitative risk analytics, VaR, CVaR, and Monte Carlo GBM projections."""
    try:
        return risk_engine.compute_risk_report(ticker.upper())
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Risk engine error: {e}")


@app.get("/api/sentiment/{ticker}", response_model=SentimentReport)
def get_sentiment(ticker: str):
    """Retrieve news stream and time-decay weighted sentiment convictions."""
    try:
        news = news_fetcher.fetch_recent_news(ticker.upper(), max_items=15)
        return sentiment_engine.process_news_stream(ticker.upper(), news)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Sentiment engine error: {e}")


@app.post("/api/backtest", response_model=BacktestResult)
def run_backtest_endpoint(req: BacktestRequest):
    """Simulate strategy returns and benchmark against S&P 500 using a long-only strategy."""
    try:
        return backtest_engine.run_backtest(ticker=req.ticker.upper(), period=req.period)
    except ValueError as exc:
        raise HTTPException(503, "Insufficient price history for backtesting") from exc
    except Exception as e:
        raise HTTPException(status_code=500, detail="Backtest unavailable") from e


if __name__ == "__main__":
    import os
    import uvicorn
    port = int(os.environ.get("PORT", settings.API_PORT))
    uvicorn.run("src.api.main:app", host="0.0.0.0", port=port, reload=settings.DEBUG)


@app.get("/api/quotes/{ticker}")
def quote_history(ticker: str):
    """Recent closes for the console watchlist, including source and cutoff."""
    ticker = ticker.upper().replace(".", "-")
    if ticker not in issuers():
        raise HTTPException(422, "Symbol not in the listing directory")
    try:
        history = risk_engine.market_fetcher.fetch_ohlcv(ticker)
    except ValueError as exc:
        raise HTTPException(503, "Quote history unavailable") from exc
    closes = history.dropna(subset=["Close"]).tail(46)
    if len(closes) < 2:
        raise HTTPException(status_code=503, detail="Quote history unavailable")
    return {
        "source": history.attrs.get("data_source", "Unknown"),
        "as_of": closes["Date"].iloc[-1].date().isoformat(),
        "closes": closes["Close"].round(4).tolist(),
    }
