"""Tests for VectorBT Algorithmic Backtest Engine."""

import pytest
from src.backtest.backtest_engine import BacktestResult, VectorBTBacktestEngine


def test_vectorbt_backtest():
    engine = VectorBTBacktestEngine()
    res = engine.run_backtest("AAPL", period="1y")

    assert isinstance(res, BacktestResult)
    assert res.ticker == "AAPL"
    assert res.benchmark == "SPY"
    assert res.initial_cash == 100_000.0
    assert res.total_trades >= 0
    assert 0.0 <= res.win_rate_pct <= 100.0
    assert len(res.equity_curve) > 0
