"""Schemas for Quantitative Risk Engine and Monte Carlo Projections."""

from pydantic import BaseModel, Field


class MonteCarloSimulationResult(BaseModel):
    """Monte Carlo Geometric Brownian Motion simulation output."""
    initial_price: float
    projection_days: int
    num_simulations: int
    mean_terminal_price: float
    median_terminal_price: float
    percentile_5th: float
    percentile_25th: float
    percentile_75th: float
    percentile_95th: float
    prob_positive_return: float
    simulated_paths: list[list[float]] = Field(
        default_factory=list,
        description="Sample representative price trajectories for charting"
    )


class QuantRiskReport(BaseModel):
    """Deterministic mathematical risk computation report."""
    ticker: str
    price_as_of: str | None = None
    market_source: str = "Unknown"
    annualized_volatility: float = Field(description="Annualized historical volatility (sigma)")
    var_95_historical: float = Field(description="1-day 95% Historical Value-at-Risk (%)")
    var_95_parametric: float = Field(description="1-day 95% Parametric Value-at-Risk (%)")
    cvar_95: float = Field(description="1-day 95% Conditional Value-at-Risk / Expected Shortfall (%)")
    sharpe_ratio: float = Field(description="Annualized Sharpe ratio using risk-free benchmark")
    sortino_ratio: float = Field(description="Sortino ratio measuring downside deviation")
    max_drawdown: float = Field(description="Peak-to-trough historical maximum drawdown (%)")
    beta_against_spy: float = Field(description="Systematic market risk Beta relative to S&P 500")
    correlation_spy: float = Field(description="Correlation coefficient with S&P 500")
    monte_carlo: MonteCarloSimulationResult
