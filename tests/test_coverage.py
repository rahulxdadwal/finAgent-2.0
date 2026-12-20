"""Check that discovery is broader than the demo and data outages stay visible."""
import json

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from scripts.build_demo import build
from src.api.main import app, risk_engine
from src.data_pipeline.market_data import MarketDataFetcher
from src.data_pipeline.news_fetcher import FinancialNewsFetcher
from src.data_pipeline.sec_edgar import SECFilingFetcher


def test_directory_in_site_and_backend(tmp_path):
    build(tmp_path)
    directory = json.loads((tmp_path / "issuers.json").read_text())
    assert len(directory) > 6000
    assert directory["IBM"][1] == SECFilingFetcher().get_cik("IBM") == "0000051143"
    assert directory["AMD"][0].startswith("ADVANCED MICRO")
    assert not (tmp_path / "demo/IBM.json").exists()


def test_fresh_quote_outside_demo(monkeypatch):
    history = pd.DataFrame({"Date": pd.date_range("2025-02-01", periods=2), "Close": [99, 100]})
    monkeypatch.setattr(risk_engine.market_fetcher, "fetch_ohlcv", lambda symbol: history)
    assert TestClient(app).get("/api/quotes/IBM").json()["closes"] == [99, 100]


def test_no_invented_news_or_prices(tmp_path, monkeypatch):
    class Missing:
        news = []
        def history(self, **kwargs):
            return pd.DataFrame()

    monkeypatch.setattr("yfinance.Ticker", lambda ticker: Missing())
    assert FinancialNewsFetcher().fetch_recent_news("IBM") == []
    cached = pd.DataFrame({"Close": [1, 2]})
    cached.attrs["data_source"] = "Synthetic"
    cached.to_parquet(tmp_path / "IBM_2y_1d.parquet")
    with pytest.raises(ValueError, match="Price history unavailable"):
        MarketDataFetcher(tmp_path).fetch_ohlcv("IBM")


def test_missing_filings_are_a_coverage_error(monkeypatch):
    def missing(**kwargs):
        raise ValueError("No annual revenue for TEST")

    monkeypatch.setattr("src.api.main.run_finagent_pipeline", missing)
    response = TestClient(app).post("/api/analyze", json={"ticker": "TEST"})
    assert response.status_code == 422
    assert "filing" in response.json()["detail"]
