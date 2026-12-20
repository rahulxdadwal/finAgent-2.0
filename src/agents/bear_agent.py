"""Adversarial Bear Agent for LangGraph Multi-Agent Debate."""

import logging
from typing import Any

from src.schemas.recommendation import DebateTurn
from src.schemas.state import FinAgentState

logger = logging.getLogger(__name__)


class BearAgent:
    """Argues downside risks, multiple compression, margin vulnerability, and macro hazards."""

    def run(self, state: FinAgentState) -> dict[str, Any]:
        """Execute Bear debate round."""
        ticker = state.get("ticker", "AAPL")
        curr_round = state.get("debate_round", 1)
        history = state.get("debate_history", [])
        fundamentals = state.get("fundamentals")
        risk = state.get("risk_metrics")
        sentiment = state.get("sentiment")
        alpha = state.get("ml_direction_signal", {})

        logger.info(f"[BearAgent] Formulating Bear thesis for {ticker} (Round {curr_round})")

        citations = []
        if fundamentals:
            if fundamentals.debt_to_equity:
                citations.append(fundamentals.debt_to_equity.citation.chunk_id)
            if fundamentals.ebitda_margin:
                citations.append(fundamentals.ebitda_margin.citation.chunk_id)

        # Downside catalysts
        catalysts = []
        dte = fundamentals.debt_to_equity.value if fundamentals and fundamentals.debt_to_equity else None
        if dte is not None:
            catalysts.append(f"Long-term debt is {dte:.2f} times shareholders’ equity.")

        if risk:
            catalysts.append(
                f"Tail risk vulnerability: 1-day 95% CVaR is {risk.cvar_95:.2f}%, with historical Max Drawdown of {risk.max_drawdown:.2f}%."
            )
            if risk.beta_against_spy > 1.0:
                catalysts.append(f"Elevated systematic exposure: Beta is {risk.beta_against_spy:.2f}x relative to S&P 500.")
            if risk.monte_carlo:
                p5 = risk.monte_carlo.percentile_5th
                s0 = risk.monte_carlo.initial_price
                downside_p5 = ((p5 - s0) / s0) * 100.0
                catalysts.append(f"The fifth percentile of simulated returns is {downside_p5:+.1f}%, corresponding to ${p5:.2f}.")

        # Rebut Bull Agent's assertions
        counter_arguments = []
        last_bull_turn = next((t for t in reversed(history) if t.speaker == "BullAgent"), None)
        if last_bull_turn:
            counter_arguments.append("A rise in capital spending could reduce future free cash flow.")

        # Compute conviction score
        base_conviction = 0.55
        if dte is not None and dte > 1.5:
            base_conviction += 0.10
        if risk and risk.var_95_historical > 2.5:
            base_conviction += 0.10
        if sentiment and sentiment.bearish_percentage > 25.0:
            base_conviction += 0.08
        if alpha and alpha.get("direction") == "BEARISH_DOWN":
            base_conviction += 0.10

        conviction = round(min(0.95, max(0.40, base_conviction)), 2)

        turn = DebateTurn(
            round_number=curr_round,
            speaker="BearAgent",
            thesis_title=f"{ticker} drawdown and market risk",
            counter_arguments=counter_arguments,
            upside_downside_catalysts=catalysts,
            evidence_citations=citations or [f"QUANT-{ticker}-CVAR"],
            conviction_score=conviction
        )

        return {
            "debate_history": [turn],
            "debate_round": curr_round + 1,  # Increment debate round after complete cycle
            "status_log": [f"[BearAgent] Submitted Round {curr_round} thesis (Conviction: {conviction:.2f})"]
        }
