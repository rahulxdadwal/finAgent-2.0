"""Arbiter Synthesis Agent Node for LangGraph Multi-Agent Architecture."""

import logging
from typing import Any, Literal

from src.schemas.recommendation import FinalRecommendation
from src.schemas.state import FinAgentState

logger = logging.getLogger(__name__)


class ArbiterAgent:
    """Supervises adversarial debate, balances risk vs reward, and issues final portfolio verdict."""

    def run(self, state: FinAgentState) -> dict[str, Any]:
        """Synthesize final consensus recommendation."""
        ticker = state.get("ticker", "AAPL")
        horizon = state.get("horizon", "12m")
        risk_profile_raw = state.get("risk_profile", "Moderate").capitalize()
        if risk_profile_raw not in ["Aggressive", "Moderate", "Conservative", "Defensive"]:
            risk_posture: Literal["Aggressive", "Moderate", "Conservative", "Defensive"] = "Moderate"
        else:
            risk_posture = risk_profile_raw  # type: ignore

        history = state.get("debate_history", [])
        fundamentals = state.get("fundamentals")
        risk = state.get("risk_metrics")
        sentiment = state.get("sentiment")
        alpha = state.get("ml_direction_signal", {})

        logger.info(f"[ArbiterAgent] Deliberating final verdict for {ticker} (Posture: {risk_posture})")

        # Extract convictions
        bull_turns = [t for t in history if t.speaker == "BullAgent"]
        bear_turns = [t for t in history if t.speaker == "BearAgent"]

        avg_bull_conv = (sum(t.conviction_score for t in bull_turns) / len(bull_turns)) if bull_turns else 0.60
        avg_bear_conv = (sum(t.conviction_score for t in bear_turns) / len(bear_turns)) if bear_turns else 0.50

        # Conviction differential: net bullish score (-1.0 to +1.0)
        net_edge = avg_bull_conv - avg_bear_conv

        # Adjust for ML alpha signal
        alpha_direction = alpha.get("direction", "NEUTRAL")
        if alpha_direction == "BULLISH_UP":
            net_edge += 0.08
        elif alpha_direction == "BEARISH_DOWN":
            net_edge -= 0.08

        # Risk posture scaling factor
        posture_weights = {
            "Aggressive": 1.25,
            "Moderate": 1.00,
            "Conservative": 0.75,
            "Defensive": 0.50
        }
        scale = posture_weights.get(risk_posture, 1.0)

        # Decide Action
        if net_edge >= 0.20 and (risk is None or risk.cvar_95 < 5.0):
            action: Literal["STRONG_BUY", "BUY", "HOLD", "SELL", "STRONG_SELL"] = "STRONG_BUY" if scale >= 1.0 else "BUY"
            base_alloc = 18.0 * scale
        elif net_edge >= 0.05:
            action = "BUY"
            base_alloc = 12.0 * scale
        elif net_edge >= -0.10:
            action = "HOLD"
            base_alloc = 6.0 * scale
        elif net_edge >= -0.25:
            action = "SELL"
            base_alloc = 2.0 * scale
        else:
            action = "STRONG_SELL"
            base_alloc = 0.0

        # Boundary allocation capping
        target_allocation = round(min(25.0, max(0.0, base_alloc)), 1)
        confidence = round(min(0.95, max(0.55, 0.50 + abs(net_edge) * 0.8)), 2)

        # Synthesis rationales
        bull_summary = (
            f"Bull case is anchored by strong top-line fundamentals (Revenue growth: "
            f"{fundamentals.revenue_growth.value:+.1f}%, EBITDA Margin: {fundamentals.ebitda_margin.value:.1f}%), "
            f"and {sentiment.bullish_percentage:.1f}% bullish sentiment distribution."
            if (fundamentals and sentiment) else "Bull case supported by historical cash flow and resilience."
        )

        bear_summary = (
            f"Bear case highlights downside vulnerabilities with 95% CVaR of {risk.cvar_95:.2f}%, "
            f"Beta of {risk.beta_against_spy:.2f}x, and persistent Debt-to-Equity leverage at {fundamentals.debt_to_equity.value:.2f}x."
            if (risk and fundamentals) else "Bear case stresses tail risk and valuation headwinds."
        )

        synthesis = (
            f"Arbiter synthesizes a {action} stance for {ticker} over a {horizon} horizon. "
            f"Bull conviction ({avg_bull_conv:.2f}) vs Bear conviction ({avg_bear_conv:.2f}) yields a net edge of "
            f"{net_edge:+.2f}. Risk-adjusted allocation is calibrated to {target_allocation}% under a {risk_posture} profile. "
            f"ML Alpha directional consensus: {alpha_direction}."
        )

        risks_to_monitor = [
            f"Daily drawdown exceeding historical 95% VaR threshold of {risk.var_95_historical if risk else 2.5:.2f}%",
            f"Compression in quarterly operating EBITDA margin below {fundamentals.ebitda_margin.value * 0.85 if fundamentals else 25.0:.1f}%",
            "Sharp reversal in institutional fund flows or escalation in regulatory litigation"
        ]

        verdict = FinalRecommendation(
            ticker=ticker,
            action=action,
            target_allocation_pct=target_allocation,
            confidence_score=confidence,
            risk_posture=risk_posture,
            synthesis_summary=synthesis,
            bull_case_summary=bull_summary,
            bear_case_summary=bear_summary,
            key_risks_to_monitor=risks_to_monitor,
            ml_direction_prediction=alpha_direction
        )

        return {
            "final_verdict": verdict,
            "status_log": [
                f"[ArbiterAgent] Finalized recommendation: {action} (Target Allocation: {target_allocation}%, "
                f"Confidence: {confidence:.2f})"
            ]
        }
