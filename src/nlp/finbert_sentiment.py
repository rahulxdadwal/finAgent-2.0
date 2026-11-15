"""FinBERT Financial Sentiment Engine with Exponential Time-Decay Weighting.

Implements Pillar 3 of FinAgent 2.0:
1. FinBERT multi-class sentiment classification (Negative, Neutral, Positive)
2. Exponential time-decay relevance weighting: w_i = exp(-lambda * delta_t)
3. Composite score generation for Market Sentiment Agent
"""

from datetime import datetime
import logging
import math
from typing import Any
import numpy as np

from src.schemas.sentiment import NewsItem, SentimentReport

logger = logging.getLogger(__name__)


class FinBERTSentimentEngine:
    """Financial NLP Sentiment Engine applying time-decay weighting to news streams."""

    def __init__(self, half_life_days: float = 3.0, model_name: str = "ProsusAI/finbert"):
        self.half_life_days = half_life_days
        # Decay constant lambda: exp(-lambda * half_life) = 0.5 => lambda = ln(2) / half_life
        self.decay_lambda = math.log(2.0) / max(self.half_life_days, 0.1)
        self.model_name = model_name
        self._classifier = None
        self._local_pipeline = None

    def _get_local_model(self):
        """Load trained local ML model artifact if present."""
        if self._local_pipeline is None:
            from pathlib import Path
            import joblib
            model_path = Path("models/sentiment_model.joblib")
            if model_path.exists():
                try:
                    self._local_pipeline = joblib.load(model_path)
                    logger.info("Loaded trained local financial sentiment model from models/sentiment_model.joblib")
                except Exception as e:
                    logger.warning(f"Failed to load local model: {e}")
                    self._local_pipeline = False
            else:
                self._local_pipeline = False
        return self._local_pipeline

    def _get_classifier(self):
        """Lazy loader for HuggingFace transformers pipeline."""
        if self._classifier is None:
            try:
                from transformers import pipeline
                logger.info(f"Loading sentiment model: {self.model_name}")
                self._classifier = pipeline(
                    "text-classification",
                    model=self.model_name,
                    tokenizer=self.model_name,
                    top_k=None,
                    device=-1  # CPU for universal local compatibility
                )
            except Exception as e:
                logger.warning(f"Could not load HuggingFace pipeline ({e}). Using financial rule-based engine.")
                self._classifier = "fallback"
        return self._classifier

    def compute_time_decay_weight(self, published_date: datetime, reference_date: datetime | None = None) -> float:
        """Compute exponential time-decay weight based on news recency: w = exp(-lambda * delta_t)."""
        ref = reference_date or datetime.now()
        # Ensure timezone compatibility
        if published_date.tzinfo is not None and ref.tzinfo is None:
            published_date = published_date.replace(tzinfo=None)
        elif published_date.tzinfo is None and ref.tzinfo is not None:
            ref = ref.replace(tzinfo=None)

        delta_days = max(0.0, (ref - published_date).total_seconds() / 86400.0)
        weight = math.exp(-self.decay_lambda * delta_days)
        return float(np.clip(weight, 0.05, 1.0))

    def predict_sentiment_scores(self, text: str) -> dict[str, float]:
        """Classify sentiment returning probabilities for positive, negative, and neutral."""
        # 1. First priority: trained local ML model
        local_model = self._get_local_model()
        if local_model and hasattr(local_model, "predict_proba"):
            try:
                probs = local_model.predict_proba([text])[0]
                # Label mapping: 0=Bearish/Negative, 1=Bullish/Positive, 2=Neutral
                neg = float(probs[0])
                pos = float(probs[1])
                neu = float(probs[2]) if len(probs) > 2 else 0.0
                return {"positive": pos, "negative": neg, "neutral": neu}
            except Exception as e:
                logger.warning(f"Local ML model prediction error: {e}")
        # 2. HuggingFace Transformer classifier fallback
        clf = self._get_classifier()
        if clf != "fallback" and callable(clf):
            try:
                res = clf(text[:512])[0]
                probs = {item["label"].lower(): float(item["score"]) for item in res}
                pos = probs.get("positive", 0.0)
                neg = probs.get("negative", 0.0)
                neu = probs.get("neutral", 0.0)
                total = pos + neg + neu
                if total > 0:
                    return {"positive": pos / total, "negative": neg / total, "neutral": neu / total}
            except Exception as e:
                logger.warning(f"Transformer inference error: {e}")

        # Deterministic financial sentiment keyword dictionary fallback
        t = text.lower()
        bull_words = ["surge", "jump", "growth", "beat", "upgrade", "record", "expansion", "accelerat", "profit", "bull", "rally", "dividend", "boost"]
        bear_words = ["drop", "fall", "miss", "downgrade", "cut", "risk", "debt", "decline", "bear", "slump", "lawsuit", "investigation", "weakness", "headwind"]

        bull_hits = sum(1 for w in bull_words if w in t)
        bear_hits = sum(1 for w in bear_words if w in t)

        if bull_hits > bear_hits:
            return {"positive": 0.75, "neutral": 0.20, "negative": 0.05}
        elif bear_hits > bull_hits:
            return {"positive": 0.05, "neutral": 0.20, "negative": 0.75}
        else:
            return {"positive": 0.15, "neutral": 0.70, "negative": 0.15}

    def process_news_stream(self, ticker: str, raw_news: list[dict[str, Any]]) -> SentimentReport:
        """Process a stream of news headlines into a decay-weighted SentimentReport."""
        if not raw_news:
            return SentimentReport(
                ticker=ticker,
                composite_sentiment_score=0.0,
                sentiment_label="Neutral",
                decay_half_life_days=self.half_life_days,
                bullish_percentage=0.0,
                bearish_percentage=0.0,
                neutral_percentage=100.0,
                key_drivers=["No recent news headlines available."],
                sample_news=[]
            )

        news_items: list[NewsItem] = []
        weighted_scores = []
        weights = []
        counts = {"positive": 0, "negative": 0, "neutral": 0}

        for item in raw_news:
            text = item.get("headline", "")
            pub_date = item.get("published_date", datetime.now())
            source = item.get("source", "Market News")

            probs = self.predict_sentiment_scores(text)
            # Normalized polarity score: pos - neg in [-1.0, +1.0]
            raw_score = probs["positive"] - probs["negative"]

            if raw_score > 0.15:
                sentiment_label = "positive"
                counts["positive"] += 1
            elif raw_score < -0.15:
                sentiment_label = "negative"
                counts["negative"] += 1
            else:
                sentiment_label = "neutral"
                counts["neutral"] += 1

            decay_weight = self.compute_time_decay_weight(pub_date)
            weighted_scores.append(raw_score * decay_weight)
            weights.append(decay_weight)

            news_items.append(
                NewsItem(
                    headline=text,
                    source=source,
                    published_date=pub_date,
                    raw_sentiment=sentiment_label,
                    sentiment_score=round(raw_score, 3),
                    time_decay_weight=round(decay_weight, 3)
                )
            )

        # Compute decay-weighted composite score
        total_w = sum(weights) if weights else 1.0
        composite_score = float(np.sum(weighted_scores) / total_w) if total_w > 0 else 0.0
        composite_score = round(float(np.clip(composite_score, -1.0, 1.0)), 3)

        total_articles = len(news_items)
        bull_pct = round((counts["positive"] / total_articles) * 100.0, 1)
        bear_pct = round((counts["negative"] / total_articles) * 100.0, 1)
        neu_pct = round((counts["neutral"] / total_articles) * 100.0, 1)

        if composite_score >= 0.20:
            overall_label = "Bullish"
        elif composite_score <= -0.20:
            overall_label = "Bearish"
        else:
            overall_label = "Neutral"

        # Sort headlines by absolute weighted impact to find key drivers
        sorted_by_impact = sorted(news_items, key=lambda n: abs(n.sentiment_score * n.time_decay_weight), reverse=True)
        key_drivers = [f"[{n.raw_sentiment.upper()}] {n.headline} ({n.source})" for n in sorted_by_impact[:4]]

        return SentimentReport(
            ticker=ticker,
            composite_sentiment_score=composite_score,
            sentiment_label=overall_label,
            decay_half_life_days=self.half_life_days,
            bullish_percentage=bull_pct,
            bearish_percentage=bear_pct,
            neutral_percentage=neu_pct,
            key_drivers=key_drivers,
            sample_news=news_items[:6]
        )
