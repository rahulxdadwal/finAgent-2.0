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
    paths = data["risk_metrics"]["monte_carlo"]["simulated_paths"]
    assert len(paths) == 1000
    assert all(len(path) == 61 for path in paths)


def test_console_routes_and_assets():
    assert 'data-page="index"' in client.get("/").text
    for page in ("index", "debate", "filings", "backtest", "architecture"):
        html = client.get(f"/static/{page}.html").text
        assert f'data-page="{page}"' in html
        assert '/static/app.js' in html
    for asset in ("mark.svg", "style.css", "surface.js", "reports.js", "app.js",
                  "icons.js", "api.js", "inter.woff2", "serif.woff2"):
        assert client.get(f"/static/{asset}").status_code == 200


def test_watchlist_source_and_recent_closes(monkeypatch):
    import pandas as pd
    from src.api.main import risk_engine

    history = pd.DataFrame({"Date": pd.date_range("2025-01-01", periods=50),
                            "Close": range(1, 51)})
    history.attrs["data_source"] = "Synthetic"
    monkeypatch.setattr(risk_engine.market_fetcher, "fetch_ohlcv", lambda ticker: history)
    assert client.get("/api/quotes/AAPL").json() == {
        "source": "Synthetic", "as_of": "2025-02-19", "closes": list(range(5, 51))
    }
    assert client.get("/api/quotes/UNKNOWN").status_code == 422
