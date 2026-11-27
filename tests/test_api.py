"""Tests for FastAPI REST Endpoints."""

import pytest
from fastapi.testclient import TestClient
from src.api.main import app

client = TestClient(app)


def test_health_endpoint():
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert "version" in data


def test_fundamentals_endpoint():
    resp = client.get("/api/fundamentals/AAPL")
    assert resp.status_code == 200
    data = resp.json()
    assert data["ticker"] == "AAPL"
    assert "revenue_growth" in data
    assert "ebitda_margin" in data


def test_risk_endpoint():
    resp = client.get("/api/risk/AAPL")
    assert resp.status_code == 200
    data = resp.json()
    assert data["ticker"] == "AAPL"
    assert "var_95_historical" in data
    assert "monte_carlo" in data


def test_sentiment_endpoint():
    resp = client.get("/api/sentiment/AAPL")
    assert resp.status_code == 200
    data = resp.json()
    assert data["ticker"] == "AAPL"
    assert "composite_sentiment_score" in data


def test_backtest_endpoint():
    resp = client.post("/api/backtest", json={"ticker": "AAPL", "period": "1y"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["ticker"] == "AAPL"
    assert "total_return_pct" in data
    assert "equity_curve" in data


def test_analyze_endpoint():
    resp = client.post(
        "/api/analyze",
        json={"ticker": "AAPL", "horizon": "12m", "risk_profile": "Moderate", "max_debate_rounds": 1},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "success"
    assert data["ticker"] == "AAPL"
    assert "final_verdict" in data
    assert len(data["debate_history"]) >= 2
