"""Market Data Ingestion with Caching & Feature Extraction."""

import logging
import time
import re
from pathlib import Path
import numpy as np
import pandas as pd
import yfinance as yf

from config.settings import settings

logger = logging.getLogger(__name__)


class MarketDataFetcher:
    """Historical OHLCV Data Manager with Local Caching."""

    def __init__(self, cache_dir: Path | None = None):
        self.cache_dir = cache_dir or (settings.CACHE_DIR / "market_data")
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def fetch_ohlcv(
        self,
        ticker: str,
        period: str = "2y",
        interval: str = "1d",
        force_refresh: bool = False
    ) -> pd.DataFrame:
        """Fetch historical price action dataframe with OHLCV and daily log returns."""
        ticker = ticker.upper().strip()
        if not re.fullmatch(r"[A-Z][A-Z0-9.-]{0,9}", ticker) or not re.fullmatch(r"[0-9]+[dym]", period):
            raise ValueError("Invalid ticker or period")
        cache_path = self.cache_dir / f"{ticker}_{period}_{interval}.parquet"

        if not force_refresh and cache_path.exists() and time.time() - cache_path.stat().st_mtime < 3600:
            try:
                df = pd.read_parquet(cache_path)
                if not df.empty and df.attrs.get("data_source") == "Yahoo Finance":
                    return df
            except Exception as e:
                logger.warning(f"Failed to read cached parquet for {ticker}: {e}")

        try:
            logger.info(f"Downloading market data for {ticker} (period={period}, interval={interval})")
            df = yf.Ticker(ticker.replace(".", "-")).history(period=period, interval=interval)
        except Exception as exc:
            raise ValueError(f"Price history unavailable for {ticker}") from exc
        required = ["Open", "High", "Low", "Close", "Volume"]
        if df.empty or not set(required).issubset(df.columns):
            raise ValueError(f"Price history unavailable for {ticker}")
        df = df.dropna(subset=required)
        if len(df) < 2 or not np.isfinite(df[required].values).all() or (df["Close"] <= 0).any():
            raise ValueError(f"Insufficient price history for {ticker}")
        df.attrs["data_source"] = "Yahoo Finance"

        # Standardize columns and compute log returns
        df = df.reset_index()
        # Handle datetime column name variance (Date or Datetime)
        date_col = "Date" if "Date" in df.columns else ("Datetime" if "Datetime" in df.columns else df.columns[0])
        df["Date"] = pd.to_datetime(df[date_col])
        df = df.sort_values("Date").reset_index(drop=True)

        df["Daily_Return"] = df["Close"].pct_change().fillna(0.0)
        df["Log_Return"] = np.log(df["Close"] / df["Close"].shift(1)).fillna(0.0)

        # Cache to parquet
        try:
            df.to_parquet(cache_path, index=False)
        except Exception as e:
            logger.warning(f"Failed to save parquet cache for {ticker}: {e}")

        return df

    def fetch_benchmark_returns(self, benchmark: str = "SPY", period: str = "2y") -> pd.Series:
        """Fetch benchmark daily returns for Beta and Sharpe computations."""
        df_bench = self.fetch_ohlcv(benchmark, period=period)
        return df_bench.set_index("Date")["Daily_Return"]
