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


def test_web_simulation_matches_vectorbt():
    import numpy as np
    import pandas as pd
    from src.backtest.backtest_engine import SingleAssetBacktestEngine

    prices = pd.Series([100., 102., 105., 98., 97., 111., 112.],
                       index=pd.date_range("2025-01-01", periods=7))
    entries = pd.Series([False, True, True, False, True, False, False], index=prices.index)
    exits = pd.Series([False, False, False, True, False, False, False], index=prices.index)
    reference = VectorBTBacktestEngine().simulate(prices, entries, exits)
    actual = SingleAssetBacktestEngine().simulate(prices, entries, exits)
    for left, right in zip(reference, actual):
        np.testing.assert_allclose(left, right)
