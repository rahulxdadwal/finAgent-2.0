"""Tests for FinBERT Sentiment Engine & Time-Decay Weighting."""

from datetime import datetime, timedelta
import pytest
from src.nlp.finbert_sentiment import FinBERTSentimentEngine


def test_time_decay_weighting():
    engine = FinBERTSentimentEngine(half_life_days=3.0)
    now = datetime.now()

    w_today = engine.compute_time_decay_weight(now, now)
    w_3days = engine.compute_time_decay_weight(now - timedelta(days=3), now)
    w_6days = engine.compute_time_decay_weight(now - timedelta(days=6), now)

    assert pytest.approx(w_today, 0.05) == 1.0
    assert pytest.approx(w_3days, 0.05) == 0.50
    assert pytest.approx(w_6days, 0.05) == 0.25


def test_sentiment_scoring():
    engine = FinBERTSentimentEngine()
    bullish_text = "Apple posts record revenue, surges on unprecedented demand and upgrades"
    scores = engine.predict_sentiment_scores(bullish_text)

    assert "positive" in scores
    assert "negative" in scores
    assert "neutral" in scores
    assert scores["positive"] > scores["negative"]


def test_news_stream_processing():
    engine = FinBERTSentimentEngine()
    now = datetime.now()
    sample_news = [
        {"headline": "Company records strong profit surge", "source": "Bloomberg", "published_date": now},
        {"headline": "Analyst downgrades price target on margin risks", "source": "Reuters", "published_date": now - timedelta(days=1)}
    ]
    report = engine.process_news_stream("AAPL", sample_news)

    assert report.ticker == "AAPL"
    assert -1.0 <= report.composite_sentiment_score <= 1.0
    assert report.sentiment_label in ["Bullish", "Bearish", "Neutral"]
    assert len(report.sample_news) == 2
