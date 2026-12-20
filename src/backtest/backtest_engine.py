"""Algorithmic Backtesting Engine using VectorBT.

Implements Pillar 4 of FinAgent 2.0:
- Historical trade signal simulation against historical OHLCV
- Benchmarking vs S&P 500 (SPY)
- Quantitative validation metrics: Sharpe, Sortino, Max Drawdown, CAGR, Win Rate
"""

import logging
from typing import Any
import numpy as np
import pandas as pd
from pydantic import BaseModel, Field

from src.data_pipeline.market_data import MarketDataFetcher

logger = logging.getLogger(__name__)


class BacktestResult(BaseModel):
    """Deterministic algorithmic backtest validation result."""
    ticker: str
    benchmark: str = "SPY"
    strategy_name: str
    period: str
    initial_cash: float
    final_equity: float
    total_return_pct: float
    benchmark_return_pct: float
    cagr_pct: float
    sharpe_ratio: float | None
    sortino_ratio: float | None
    max_drawdown_pct: float
    benchmark_max_drawdown_pct: float
    win_rate_pct: float | None
    total_trades: int
    profit_factor: float | None
    equity_curve: list[dict[str, Any]] = Field(default_factory=list)


class VectorBTBacktestEngine:
    """Simulates trading strategy executions using VectorBT with benchmark comparisons."""

    def __init__(self, market_fetcher: MarketDataFetcher | None = None, initial_cash: float = 100_000.0):
        self.market_fetcher = market_fetcher or MarketDataFetcher()
        self.initial_cash = initial_cash

    def run_backtest(
        self,
        ticker: str,
        period: str = "2y",
        strategy_type: str = "agent_momentum_trend",
        fast_window: int = 10,
        slow_window: int = 40,
        rsi_window: int = 14,
        rsi_oversold: float = 35.0,
        rsi_overbought: float = 70.0
    ) -> BacktestResult:
        """Evaluate the strategy on overlapping trading days."""
        ticker = ticker.upper().strip()
        logger.info(f"Running backtest for {ticker} ({period}, strategy={strategy_type})")

        # 1. Fetch asset and benchmark data
        df_asset = self.market_fetcher.fetch_ohlcv(ticker, period=period)
        df_bench = self.market_fetcher.fetch_ohlcv("SPY", period=period)

        if df_asset.empty or len(df_asset) < 50:
            raise ValueError(f"Insufficient historical data to backtest {ticker}")

        if df_bench.empty or any(df.attrs.get("data_source") == "Synthetic" for df in (df_asset, df_bench)):
            raise ValueError("Historical prices unavailable")
        prices = pd.concat([df.set_index("Date")["Close"] for df in (df_asset, df_bench)],
                           axis=1, join="inner").dropna().sort_index()
        if len(prices) < 50:
            raise ValueError("Insufficient overlapping trading days")
        close_series, bench_close = prices.iloc[:, 0], prices.iloc[:, 1]

        # 2. Signal Generation
        # Dual Moving Average Crossover + RSI Reversion Filter
        fast_ma = close_series.rolling(fast_window).mean()
        slow_ma = close_series.rolling(slow_window).mean()

        delta = close_series.diff()
        gain = (delta.where(delta > 0, 0.0)).rolling(rsi_window).mean()
        loss = (-delta.where(delta < 0, 0.0)).rolling(rsi_window).mean()
        rs = gain / (loss + 1e-8)
        rsi = 100.0 - (100.0 / (1.0 + rs))

        # Entry when fast MA crosses above slow MA and RSI not overbought
        entries = (fast_ma > slow_ma) & (fast_ma.shift(1) <= slow_ma.shift(1)) & (rsi < rsi_overbought)
        # Exit when fast MA crosses below slow MA or RSI overbought
        exits = (fast_ma < slow_ma) & (fast_ma.shift(1) >= slow_ma.shift(1)) | (rsi > 80.0)

        equity_series, pnl = self.simulate(close_series, entries, exits)
        final_val = float(equity_series.iloc[-1])
        total_ret = (final_val / self.initial_cash - 1) * 100
        total_trades = len(pnl)
        win_rate = round(float((pnl > 0).mean()) * 100, 2) if total_trades else None
        gains = float(pnl[pnl > 0].sum())
        losses = -float(pnl[pnl < 0].sum())
        pf_val = round(gains / losses, 2) if losses else None
        daily = equity_series.pct_change().fillna(0.0)

        def ratio(scale):
            return round(float(daily.mean() * np.sqrt(252) / scale), 2) if scale > 0 else None

        sharpe = ratio(daily.std())
        sortino = ratio(np.sqrt(np.mean(daily.clip(upper=0) ** 2)))
        max_dd = (equity_series / equity_series.cummax() - 1).min() * 100
        bench_ret = float((bench_close.iloc[-1] / bench_close.iloc[0] - 1.0) * 100.0)
        bench_cummax = bench_close.cummax()
        bench_dd = float(((bench_close - bench_cummax) / bench_cummax).min() * 100.0)

        # CAGR
        days = len(close_series)
        years = max(days / 252.0, 0.2)
        cagr = float(((final_val / self.initial_cash) ** (1.0 / years) - 1.0) * 100.0)

        # Formulate downsampled equity curve points
        curve_records = []
        step = max(1, len(equity_series) // 60)
        dates = equity_series.index[::step].union(equity_series.index[-1:])
        for dt in dates:
            d_str = dt.strftime("%Y-%m-%d") if hasattr(dt, "strftime") else str(dt)[:10]
            val_strat = float(equity_series.loc[dt])
            val_bench = float(
                self.initial_cash * (bench_close.asof(dt) / bench_close.iloc[0])
                if dt in bench_close.index or not bench_close.empty else self.initial_cash
            )
            curve_records.append({
                "date": d_str,
                "strategy_equity": round(val_strat, 2),
                "benchmark_equity": round(val_bench, 2)
            })

        return BacktestResult(
            ticker=ticker,
            benchmark="SPY",
            strategy_name=f"FinAgent Dynamic Trend & Mean Reversion ({fast_window}/{slow_window})",
            period=period,
            initial_cash=round(self.initial_cash, 2),
            final_equity=round(final_val, 2),
            total_return_pct=round(total_ret, 2),
            benchmark_return_pct=round(bench_ret, 2),
            cagr_pct=round(cagr, 2),
            sharpe_ratio=sharpe,
            sortino_ratio=sortino,
            max_drawdown_pct=round(float(max_dd), 2),
            benchmark_max_drawdown_pct=round(-abs(bench_dd), 2),
            win_rate_pct=win_rate,
            total_trades=total_trades,
            profit_factor=pf_val,
            equity_curve=curve_records
        )

    def simulate(self, close_series, entries, exits):
        # 3. VectorBT Simulation
        import vectorbt as vbt

        pf = vbt.Portfolio.from_signals(
            close=close_series,
            entries=entries,
            exits=exits,
            init_cash=self.initial_cash,
            fees=0.001,  # 10 bps slippage/commission
            freq="1D"
        )

        return pf.value(), pf.trades.pnl.values


class SingleAssetBacktestEngine(VectorBTBacktestEngine):
    """Same long-only strategy without runtime compilation on the web server."""

    def simulate(self, close_series, entries, exits):
        fee = 0.001
        cash = self.initial_cash
        shares = 0.0
        values, pnl = [], []
        for price, enter, exit_trade in zip(close_series, entries, exits):
            if shares and exit_trade:
                proceeds = shares * price * (1 - fee)
                pnl.append(proceeds - cash)
                cash, shares = proceeds, 0.0
            elif not shares and enter:
                shares = cash / (price * (1 + fee))
            values.append(shares * price if shares else cash)
        # VectorBT counts open trades at the last mark without a closing fee.
        if shares:
            pnl.append(values[-1] - cash)
        return pd.Series(values, index=close_series.index), np.asarray(pnl)
