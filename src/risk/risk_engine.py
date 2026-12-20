"""Quantitative Risk Engine & Monte Carlo Simulation.

Implements Pillar 3 of FinAgent 2.0:
- Historical & Parametric Value-at-Risk (VaR at 95% confidence)
- Conditional Value-at-Risk (CVaR / Expected Shortfall)
- Annualized Sharpe & Sortino ratios against risk-free benchmark
- Historical Maximum Drawdown (Peak-to-Trough)
- Systematic Beta & Correlation relative to S&P 500 (SPY)
- Monte Carlo Geometric Brownian Motion (GBM) simulation trajectories
"""

import logging
from typing import Any
import numpy as np
import pandas as pd
from scipy import stats

from config.settings import settings
from src.data_pipeline.market_data import MarketDataFetcher
from src.schemas.risk import MonteCarloSimulationResult, QuantRiskReport

logger = logging.getLogger(__name__)


class QuantitativeRiskEngine:
    """Deterministic mathematical risk engine for portfolio valuation and downside analysis."""

    def __init__(
        self,
        market_fetcher: MarketDataFetcher | None = None,
        risk_free_rate: float | None = None,
        confidence_level: float = 0.95
    ):
        self.market_fetcher = market_fetcher or MarketDataFetcher()
        self.risk_free_rate = risk_free_rate if risk_free_rate is not None else settings.DEFAULT_RISK_FREE_RATE
        self.confidence_level = confidence_level

    def compute_risk_report(
        self,
        ticker: str,
        period: str = "2y",
        simulations: int = 1000,
        projection_days: int = 60
    ) -> QuantRiskReport:
        """Execute full quantitative risk analysis and Monte Carlo projection for ticker."""
        ticker = ticker.upper().strip()
        df = self.market_fetcher.fetch_ohlcv(ticker, period=period)
        if df.empty or len(df) < 20:
            raise ValueError(f"Insufficient historical data for {ticker}")

        returns = df["Daily_Return"].dropna().values
        latest_price = float(df["Close"].iloc[-1])

        # 1. Volatility
        daily_vol = float(np.std(returns, ddof=1))
        annualized_vol = round(daily_vol * np.sqrt(252) * 100.0, 2)

        # 2. Historical VaR & Parametric VaR (1-day, 95% confidence)
        alpha = 1.0 - self.confidence_level  # 0.05
        q_alpha = float(np.percentile(returns, alpha * 100.0))
        var_95_hist = round(max(0.0, -q_alpha * 100.0), 2)

        z_score = float(stats.norm.ppf(self.confidence_level))
        mean_ret = float(np.mean(returns))
        var_95_param = round(max(0.0, -(mean_ret - z_score * daily_vol) * 100.0), 2)

        # 3. CVaR / Expected Shortfall (1-day, 95%)
        tail_losses = returns[returns <= q_alpha]
        cvar_95 = round(max(var_95_hist, -float(np.mean(tail_losses)) * 100.0) if len(tail_losses) > 0 else var_95_hist, 2)

        # 4. Sharpe Ratio & Sortino Ratio
        daily_rf = self.risk_free_rate / 252.0
        excess_returns = returns - daily_rf
        mean_excess = np.mean(excess_returns)
        sharpe = round(float(mean_excess / daily_vol * np.sqrt(252)) if daily_vol > 0 else 0.0, 2)

        downside_returns = np.minimum(excess_returns, 0.0)
        downside_std = float(np.sqrt(np.mean(downside_returns**2)))
        sortino = round(float(mean_excess / downside_std * np.sqrt(252)) if downside_std > 0 else 0.0, 2)

        # 5. Maximum Drawdown
        prices = df["Close"].values
        cumulative_max = np.maximum.accumulate(prices)
        drawdowns = (prices - cumulative_max) / cumulative_max
        max_drawdown = round(float(np.min(drawdowns) * 100.0), 2)

        # 6. Beta and Correlation against SPY benchmark
        beta_spy, corr_spy = self._compute_benchmark_covariance(df, ticker)

        # 7. Monte Carlo Simulation (GBM)
        mc_result = self.run_monte_carlo_gbm(
            initial_price=latest_price,
            annual_drift=float(mean_ret * 252.0),
            annual_volatility=float(daily_vol * np.sqrt(252.0)),
            projection_days=projection_days,
            num_simulations=simulations,
            sample_paths_count=min(1000, simulations)
        )

        return QuantRiskReport(
            price_as_of=df["Date"].iloc[-1].date().isoformat(),
            market_source=df.attrs.get("data_source", "Unknown"),
            ticker=ticker,
            annualized_volatility=annualized_vol,
            var_95_historical=var_95_hist,
            var_95_parametric=var_95_param,
            cvar_95=cvar_95,
            sharpe_ratio=sharpe,
            sortino_ratio=sortino,
            max_drawdown=max_drawdown,
            beta_against_spy=beta_spy,
            correlation_spy=corr_spy,
            monte_carlo=mc_result
        )

    def _compute_benchmark_covariance(self, df_asset: pd.DataFrame, ticker: str) -> tuple[float, float]:
        """Compute Beta and Pearson correlation against SPY returns."""
        try:
            if ticker == "SPY":
                return 1.00, 1.00

            df_spy = self.market_fetcher.fetch_ohlcv("SPY", period="2y")
            if df_spy.empty:
                raise ValueError("Insufficient benchmark data")

            # Align on Date index
            df_a = df_asset[["Date", "Daily_Return"]].rename(columns={"Daily_Return": "asset_ret"})
            df_b = df_spy[["Date", "Daily_Return"]].rename(columns={"Daily_Return": "spy_ret"})
            merged = pd.merge(df_a, df_b, on="Date").dropna()

            if len(merged) < 20:
                raise ValueError("Insufficient benchmark data")

            cov = np.cov(merged["asset_ret"], merged["spy_ret"])
            var_spy = cov[1, 1]
            cov_asset_spy = cov[0, 1]

            beta = float(cov_asset_spy / var_spy) if var_spy > 0 else float("nan")
            corr = float(np.corrcoef(merged["asset_ret"], merged["spy_ret"])[0, 1])

            if not np.isfinite([beta, corr]).all():
                raise ValueError("Undefined benchmark statistics")
            return round(beta, 2), round(corr, 2)
        except Exception as e:
            logger.warning(f"Error computing SPY covariance for {ticker}: {e}")
            raise ValueError("Insufficient benchmark data")

    def run_monte_carlo_gbm(
        self,
        initial_price: float,
        annual_drift: float,
        annual_volatility: float,
        projection_days: int = 60,
        num_simulations: int = 1000,
        sample_paths_count: int = 15
    ) -> MonteCarloSimulationResult:
        """Run Geometric Brownian Motion (GBM) Monte Carlo simulation."""
        dt = 1.0 / 252.0
        # Drift adjustment: (mu - 0.5 * sigma^2) * dt
        mu = annual_drift
        sigma = max(annual_volatility, 0.05)
        drift = (mu - 0.5 * sigma**2) * dt
        diffusion = sigma * np.sqrt(dt)

        # Generate standard normal random increments: shape (num_simulations, projection_days)
        np.random.seed(42)  # For reproducible deterministic bounds
        random_shocks = np.random.normal(0, 1, size=(num_simulations, projection_days))
        log_returns = drift + diffusion * random_shocks

        # Cumulative price trajectories: S_t = S_0 * exp(cumsum)
        trajectories = np.zeros((num_simulations, projection_days + 1))
        trajectories[:, 0] = initial_price
        trajectories[:, 1:] = initial_price * np.exp(np.cumsum(log_returns, axis=1))

        terminal_prices = trajectories[:, -1]

        # Representative subset for chart rendering
        step = max(1, num_simulations // sample_paths_count)
        sampled = trajectories[::step][:sample_paths_count].round(2).tolist()

        return MonteCarloSimulationResult(
            initial_price=round(initial_price, 2),
            projection_days=projection_days,
            num_simulations=num_simulations,
            mean_terminal_price=round(float(np.mean(terminal_prices)), 2),
            median_terminal_price=round(float(np.median(terminal_prices)), 2),
            percentile_5th=round(float(np.percentile(terminal_prices, 5.0)), 2),
            percentile_25th=round(float(np.percentile(terminal_prices, 25.0)), 2),
            percentile_75th=round(float(np.percentile(terminal_prices, 75.0)), 2),
            percentile_95th=round(float(np.percentile(terminal_prices, 95.0)), 2),
            prob_positive_return=round(float(np.mean(terminal_prices > initial_price)), 3),
            simulated_paths=sampled
        )
