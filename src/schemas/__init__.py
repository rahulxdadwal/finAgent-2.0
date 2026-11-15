"""FinAgent 2.0 Schemas Package."""

from src.schemas.fundamentals import FinancialMetric, FundamentalsReport, MetricCitation
from src.schemas.risk import MonteCarloSimulationResult, QuantRiskReport
from src.schemas.sentiment import NewsItem, SentimentReport
from src.schemas.recommendation import DebateTurn, FinalRecommendation
from src.schemas.state import FinAgentState

__all__ = [
    "MetricCitation",
    "FinancialMetric",
    "FundamentalsReport",
    "MonteCarloSimulationResult",
    "QuantRiskReport",
    "NewsItem",
    "SentimentReport",
    "DebateTurn",
    "FinalRecommendation",
    "FinAgentState",
]
