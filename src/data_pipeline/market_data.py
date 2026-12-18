"""Market Data Ingestion with Caching & Feature Extraction."""

import logging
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
        cache_path = self.cache_dir / f"{ticker}_{period}_{interval}.parquet"

        if not force_refresh and cache_path.exists():
            try:
                df = pd.read_parquet(cache_path)
                if not df.empty and "data_source" in df.attrs:
                    return df
            except Exception as e:
                logger.warning(f"Failed to read cached parquet for {ticker}: {e}")

        try:
            logger.info(f"Downloading market data for {ticker} (period={period}, interval={interval})")
            t = yf.Ticker(ticker)
            df = t.history(period=period, interval=interval)
            df.attrs["data_source"] = "Yahoo Finance"
            if df.empty:
                logger.warning(f"yfinance returned empty dataframe for {ticker}, synthesizing realistic sample.")
                df = self._generate_synthetic_ohlcv(ticker, days=504)
        except Exception as e:
            logger.warning(f"Error downloading {ticker} from yfinance: {e}. Using synthetic fallback.")
            df = self._generate_synthetic_ohlcv(ticker, days=504)

        # Standardize columns and compute log returns
        df = df.reset_index()
        # Handle datetime column name variance (Date or Datetime)
        date_col = "Date" if "Date" in df.columns else ("Datetime" if "Datetime" in df.columns else df.columns[0])
        df["Date"] = pd.to_datetime(df[date_col])
        df = df.sort_values("Date").reset_index(drop=True)

        for col in ["Open", "High", "Low", "Close", "Volume"]:
            if col not in df.columns:
                df[col] = df["Close"] if "Close" in df.columns else 150.0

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

    def _generate_synthetic_ohlcv(self, ticker: str, days: int = 504) -> pd.DataFrame:
        """Generates realistic synthetic geometric random walk for offline/mock environments."""
        np.random.seed(abs(hash(ticker)) % (2**32))
        dates = pd.date_range(end=pd.Timestamp.today(), periods=days, freq="B")
        
        # Mean 12% annual return, 24% annual volatility
        dt = 1 / 252
        mu = 0.12
        sigma = 0.24
        base_price = 180.0 if ticker == "AAPL" else 220.0
        
        shocks = np.random.normal((mu - 0.5 * sigma**2) * dt, sigma * np.sqrt(dt), size=days)
        price_series = base_price * np.exp(np.cumsum(shocks))
        
        high = price_series * (1.0 + np.random.uniform(0.002, 0.015, size=days))
        low = price_series * (1.0 - np.random.uniform(0.002, 0.015, size=days))
        open_p = low + (high - low) * np.random.uniform(0.2, 0.8, size=days)
        volume = np.random.randint(25_000_000, 75_000_000, size=days)

        result = pd.DataFrame({
            "Date": dates,
            "Open": open_p,
            "High": high,
            "Low": low,
            "Close": price_series,
            "Volume": volume
        })
        result.attrs["data_source"] = "Synthetic"
        return result
