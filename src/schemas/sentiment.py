"""Schemas for FinBERT Sentiment Analysis and News Ingestion."""

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class NewsItem(BaseModel):
    """Individual financial news item with time-decay weighting."""
    headline: str
    source: str
    published_date: datetime
    raw_sentiment: Literal["positive", "negative", "neutral"]
    sentiment_score: float = Field(ge=-1.0, le=1.0, description="Normalized score: -1 (bearish) to +1 (bullish)")
    time_decay_weight: float = Field(ge=0.0, le=1.0, description="Exponential time-decay relevance weight")


class SentimentReport(BaseModel):
    """Consolidated market sentiment report for multi-agent state."""
    ticker: str
    composite_sentiment_score: float = Field(ge=-1.0, le=1.0, description="Decay-weighted sentiment score")
    sentiment_label: Literal["Bullish", "Bearish", "Neutral"]
    decay_half_life_days: float = Field(default=3.0, description="Half life parameter for news decay")
    bullish_percentage: float = Field(ge=0.0, le=100.0)
    bearish_percentage: float = Field(ge=0.0, le=100.0)
    neutral_percentage: float = Field(ge=0.0, le=100.0)
    key_drivers: list[str] = Field(description="Top catalyst headlines driving tone")
    sample_news: list[NewsItem] = Field(default_factory=list)
