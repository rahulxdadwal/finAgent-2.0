"""News & Earnings Call Ingestion Pipeline."""

from datetime import datetime
import logging
from typing import Any
import yfinance as yf


logger = logging.getLogger(__name__)


class FinancialNewsFetcher:
    """Retrieves financial headlines, analyst commentary, and earnings items."""

    def __init__(self):
        pass

    def fetch_recent_news(self, ticker: str, max_items: int = 15) -> list[dict[str, Any]]:
        """Fetch latest raw news items for a ticker."""
        ticker = ticker.upper().strip()
        news_list = []
        try:
            t = yf.Ticker(ticker)
            raw_news = getattr(t, "news", []) or []
            for item in raw_news[:max_items]:
                # Handle nested Yahoo Finance news schemas
                title = item.get("title") or item.get("content", {}).get("title", "")
                pub_time = item.get("providerPublishTime") or item.get("content", {}).get("pubDate")
                publisher = item.get("publisher") or item.get("content", {}).get("provider", {}).get("displayName", "Financial Press")
                
                if isinstance(pub_time, (int, float)):
                    pub_dt = datetime.fromtimestamp(pub_time)
                elif isinstance(pub_time, str):
                    try:
                        pub_dt = datetime.fromisoformat(pub_time.replace("Z", "+00:00"))
                    except Exception:
                        continue
                else:
                    continue

                if title:
                    news_list.append({
                        "headline": title,
                        "source": publisher,
                        "published_date": pub_dt,
                        "summary": item.get("summary") or title
                    })
        except Exception as e:
            logger.warning(f"Failed to fetch live yfinance news for {ticker}: {e}")
        return news_list
