"""Market Sentiment Agent Node for LangGraph Multi-Agent Architecture."""

import logging
from typing import Any

from src.data_pipeline.news_fetcher import FinancialNewsFetcher
from src.nlp.finbert_sentiment import FinBERTSentimentEngine
from src.schemas.state import FinAgentState

logger = logging.getLogger(__name__)


class MarketSentimentAgent:
    """Ingests live financial news feeds and computes time-decay weighted sentiment scores."""

    def __init__(
        self,
        news_fetcher: FinancialNewsFetcher | None = None,
        sentiment_engine: FinBERTSentimentEngine | None = None
    ):
        self.news_fetcher = news_fetcher or FinancialNewsFetcher()
        self.sentiment_engine = sentiment_engine or FinBERTSentimentEngine()

    def run(self, state: FinAgentState) -> dict[str, Any]:
        """Execute sentiment analysis node in LangGraph."""
        ticker = state.get("ticker", "AAPL").upper().strip()
        logger.info(f"[MarketSentimentAgent] Processing news and sentiment for {ticker}")

        raw_news = self.news_fetcher.fetch_recent_news(ticker, max_items=12)
        report = self.sentiment_engine.process_news_stream(ticker, raw_news)

        return {
            "sentiment": report,
            "status_log": [
                f"[MarketSentimentAgent] Computed composite sentiment {report.composite_sentiment_score:+.2f} "
                f"({report.sentiment_label}) across {len(report.sample_news)} weighted articles"
            ]
        }
