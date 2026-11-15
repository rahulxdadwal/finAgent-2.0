"""Quantitative Risk & ML Alpha Agent Node for LangGraph Multi-Agent Architecture."""

import logging
from typing import Any

from src.ml.alpha_model import AlphaDirectionPredictor
from src.risk.risk_engine import QuantitativeRiskEngine
from src.schemas.state import FinAgentState

logger = logging.getLogger(__name__)


class QuantitativeRiskAgent:
    """Calculates deterministic mathematical risk metrics, Monte Carlo simulations, and ML alpha signals."""

    def __init__(
        self,
        risk_engine: QuantitativeRiskEngine | None = None,
        alpha_predictor: AlphaDirectionPredictor | None = None
    ):
        self.risk_engine = risk_engine or QuantitativeRiskEngine()
        self.alpha_predictor = alpha_predictor or AlphaDirectionPredictor()

    def run(self, state: FinAgentState) -> dict[str, Any]:
        """Execute risk computation and alpha forecasting in LangGraph."""
        ticker = state.get("ticker", "AAPL").upper().strip()
        logger.info(f"[QuantitativeRiskAgent] Calculating risk profile & alpha signal for {ticker}")

        risk_report = self.risk_engine.compute_risk_report(ticker)
        alpha_signal = self.alpha_predictor.predict_alpha_signal(ticker)

        return {
            "risk_metrics": risk_report,
            "ml_direction_signal": alpha_signal,
            "status_log": [
                f"[QuantitativeRiskAgent] Computed VaR95={risk_report.var_95_historical}%, "
                f"CVaR95={risk_report.cvar_95}%, Sharpe={risk_report.sharpe_ratio}, "
                f"Beta={risk_report.beta_against_spy}, AlphaDirection={alpha_signal['direction']}"
            ]
        }
