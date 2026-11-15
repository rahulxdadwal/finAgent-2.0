"""Tests for Quantitative Risk Engine & Monte Carlo Simulation."""

import pytest
from src.risk.risk_engine import QuantitativeRiskEngine
from src.schemas.risk import QuantRiskReport


def test_quantitative_risk_engine_metrics():
    engine = QuantitativeRiskEngine()
    report = engine.compute_risk_report("AAPL", period="1y", simulations=100, projection_days=30)

    assert isinstance(report, QuantRiskReport)
    assert report.ticker == "AAPL"
    assert report.annualized_volatility > 0.0
    assert report.var_95_historical >= 0.0
    assert report.var_95_parametric >= 0.0
    assert report.cvar_95 >= report.var_95_historical
    assert report.max_drawdown <= 0.0
    assert -1.0 <= report.correlation_spy <= 1.0


def test_monte_carlo_simulation():
    engine = QuantitativeRiskEngine()
    mc = engine.run_monte_carlo_gbm(
        initial_price=150.0,
        annual_drift=0.10,
        annual_volatility=0.20,
        projection_days=30,
        num_simulations=200
    )

    assert mc.initial_price == 150.0
    assert mc.projection_days == 30
    assert mc.num_simulations == 200
    assert mc.percentile_5th <= mc.percentile_25th <= mc.median_terminal_price <= mc.percentile_75th <= mc.percentile_95th
    assert 0.0 <= mc.prob_positive_return <= 1.0
    assert len(mc.simulated_paths) > 0
