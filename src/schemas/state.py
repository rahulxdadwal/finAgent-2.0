"""LangGraph Multi-Agent State Definition."""

from typing import Annotated, TypedDict
import operator

from src.schemas.fundamentals import FundamentalsReport
from src.schemas.risk import QuantRiskReport
from src.schemas.sentiment import SentimentReport
from src.schemas.recommendation import DebateTurn, FinalRecommendation


class FinAgentState(TypedDict):
    """Global TypedDict state flowing through LangGraph nodes."""
    ticker: str
    horizon: str
    risk_profile: str
    fundamentals: FundamentalsReport | None
    risk_metrics: QuantRiskReport | None
    sentiment: SentimentReport | None
    ml_direction_signal: dict | None
    debate_history: Annotated[list[DebateTurn], operator.add]
    debate_round: int
    max_debate_rounds: int
    final_verdict: FinalRecommendation | None
    status_log: Annotated[list[str], operator.add]
    error: str | None
