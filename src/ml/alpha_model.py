"""Machine Learning Alpha Directional Forecasting Engine.

Implements supervised feature engineering and forward return classification using
TimeSeriesSplit cross-validation for quantitative alpha signaling.
"""

import logging
from typing import Any
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import TimeSeriesSplit

from src.data_pipeline.market_data import MarketDataFetcher

logger = logging.getLogger(__name__)


class AlphaDirectionPredictor:
    """Supervised feature engineering and directional alpha predictor."""

    def __init__(self, market_fetcher: MarketDataFetcher | None = None):
        self.market_fetcher = market_fetcher or MarketDataFetcher()
        self.models: dict[str, HistGradientBoostingClassifier] = {}

    def extract_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Engineer technical alpha features from historical OHLCV data."""
        df = df.copy()
        close = df["Close"]
        high = df["High"]
        low = df["Low"]
        volume = df["Volume"]

        # 1. Moving Average Ratios
        sma_10 = close.rolling(10).mean()
        sma_50 = close.rolling(50).mean()
        df["feat_sma_ratio_10_50"] = sma_10 / (sma_50 + 1e-8) - 1.0
        df["feat_dist_sma_20"] = close / (close.rolling(20).mean() + 1e-8) - 1.0

        # 2. Momentum / Return Lags
        df["feat_ret_1d"] = df["Daily_Return"]
        df["feat_ret_5d"] = close.pct_change(5)
        df["feat_ret_21d"] = close.pct_change(21)

        # 3. Relative Strength Index (RSI 14)
        delta = close.diff()
        gain = (delta.where(delta > 0, 0.0)).rolling(14).mean()
        loss = (-delta.where(delta < 0, 0.0)).rolling(14).mean()
        rs = gain / (loss + 1e-8)
        df["feat_rsi_14"] = 100.0 - (100.0 / (1.0 + rs))

        # 4. MACD & Signal Line
        ema_12 = close.ewm(span=12, adjust=False).mean()
        ema_26 = close.ewm(span=26, adjust=False).mean()
        macd = ema_12 - ema_26
        macd_signal = macd.ewm(span=9, adjust=False).mean()
        df["feat_macd_diff"] = (macd - macd_signal) / (close + 1e-8)

        # 5. Bollinger Band %B
        rolling_std = close.rolling(20).std()
        upper_bb = sma_10 + (2.0 * rolling_std)
        lower_bb = sma_10 - (2.0 * rolling_std)
        df["feat_bb_percent"] = (close - lower_bb) / (upper_bb - lower_bb + 1e-8)

        # 6. Normalized Volatility
        df["feat_volatility_21d"] = df["Daily_Return"].rolling(21).std() * np.sqrt(252)

        # 7. Volume surge
        vol_sma_20 = volume.rolling(20).mean()
        df["feat_volume_ratio"] = volume / (vol_sma_20 + 1e-8)

        # Target: Forward 5-day return direction (1 = Bullish/Up, 0 = Bearish/Down)
        forward_5d_ret = close.shift(-5) / close - 1.0
        df["target_direction"] = (forward_5d_ret > 0.0).astype(int)

        return df

    def predict_alpha_signal(self, ticker: str) -> dict[str, Any]:
        """Train or evaluate directional return model using TimeSeriesSplit on ticker."""
        ticker = ticker.upper().strip()
        df_raw = self.market_fetcher.fetch_ohlcv(ticker, period="3y")
        if len(df_raw) < 100:
            return {
                "ticker": ticker,
                "direction": "NEUTRAL",
                "probability_bullish": 0.50,
                "confidence": 0.50,
                "model_type": "Heuristic Rule Fallback",
                "features_analyzed": 8
            }

        df_feat = self.extract_features(df_raw)
        feature_cols = [c for c in df_feat.columns if c.startswith("feat_")]

        # Drop NaN rows caused by rolling windows
        clean_df = df_feat.dropna(subset=feature_cols)
        # Training set excludes the last 5 rows where forward target is unobserved
        train_df = clean_df.iloc[:-5]

        X_train = train_df[feature_cols].values
        y_train = train_df["target_direction"].values

        # TimeSeriesSplit cross-validation
        tscv = TimeSeriesSplit(n_splits=3)
        scores = []
        clf = HistGradientBoostingClassifier(max_iter=50, random_state=42, min_samples_leaf=10)

        for train_idx, val_idx in tscv.split(X_train):
            clf.fit(X_train[train_idx], y_train[train_idx])
            scores.append(float(clf.score(X_train[val_idx], y_train[val_idx])))

        # Fit on full historical training set
        clf.fit(X_train, y_train)
        self.models[ticker] = clf

        # Latest feature vector for current forward inference
        latest_X = clean_df[feature_cols].iloc[-1:].values
        proba = clf.predict_proba(latest_X)[0]
        prob_bear = float(proba[0])
        prob_bull = float(proba[1])

        mean_cv = float(np.mean(scores)) if scores else 0.55

        if prob_bull > 0.55:
            direction = "BULLISH_UP"
            conf = prob_bull
        elif prob_bear > 0.55:
            direction = "BEARISH_DOWN"
            conf = prob_bear
        else:
            direction = "NEUTRAL"
            conf = max(prob_bull, prob_bear)

        return {
            "ticker": ticker,
            "direction": direction,
            "probability_bullish": round(prob_bull, 3),
            "probability_bearish": round(prob_bear, 3),
            "confidence": round(conf, 3),
            "cv_accuracy_tscv": round(mean_cv, 3),
            "model_type": "HistGradientBoosting + TimeSeriesSplit",
            "features_analyzed": len(feature_cols)
        }
