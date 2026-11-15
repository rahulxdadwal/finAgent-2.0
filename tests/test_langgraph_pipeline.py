"""Tests for LangGraph Multi-Agent Debate Workflow."""

import pytest
from src.graph.state_graph import run_finagent_pipeline
from src.schemas.recommendation import FinalRecommendation


def test_langgraph_pipeline_execution():
    res = run_finagent_pipeline(
        ticker="AAPL",
        horizon="12m",
        risk_profile="Moderate",
        max_debate_rounds=1
    )

    assert res["ticker"] == "AAPL"
    assert res["fundamentals"] is not None
    assert res["risk_metrics"] is not None
    assert res["sentiment"] is not None
    assert len(res["debate_history"]) >= 2  # At least 1 Bull and 1 Bear turn

    verdict = res["final_verdict"]
    assert isinstance(verdict, FinalRecommendation)
    assert verdict.action in ["STRONG_BUY", "BUY", "HOLD", "SELL", "STRONG_SELL"]
    assert 0.0 <= verdict.target_allocation_pct <= 100.0
    assert 0.0 <= verdict.confidence_score <= 1.0
    assert len(verdict.key_risks_to_monitor) > 0
