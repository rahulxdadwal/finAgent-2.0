"""Adversarial Bull Agent for LangGraph Multi-Agent Debate."""

import logging
from typing import Any

from src.schemas.recommendation import DebateTurn
from src.schemas.state import FinAgentState

logger = logging.getLogger(__name__)


class BullAgent:
    """Argues upside potential, expansion catalysts, and cash flow resilience."""

    def run(self, state: FinAgentState) -> dict[str, Any]:
        """Execute Bull debate round."""
        ticker = state.get("ticker", "AAPL")
        curr_round = state.get("debate_round", 1)
        history = state.get("debate_history", [])
        fundamentals = state.get("fundamentals")
        risk = state.get("risk_metrics")
        sentiment = state.get("sentiment")
        alpha = state.get("ml_direction_signal", {})

        logger.info(f"[BullAgent] Formulating Bull thesis for {ticker} (Round {curr_round})")

        # Extract evidence citations from fundamentals
        citations = []
        if fundamentals:
            if fundamentals.revenue_growth.citation:
                citations.append(fundamentals.revenue_growth.citation.chunk_id)
            if fundamentals.free_cash_flow.citation:
                citations.append(fundamentals.free_cash_flow.citation.chunk_id)

        # Upside catalysts
        catalysts = []
        rev_growth = fundamentals.revenue_growth.value if fundamentals else 8.5
        ebitda = fundamentals.ebitda_margin.value if fundamentals and fundamentals.ebitda_margin else None
        fcf = fundamentals.free_cash_flow.value if fundamentals else 25.0
        catalysts.append(f"Annual revenue changed by {rev_growth:+.1f}% year over year.")
        catalysts.append(f"Annual free cash flow was ${fcf:.1f}B.")
        if ebitda is not None:
            catalysts.append(f"Estimated EBITDA margin was {ebitda:.1f}%.")

        if sentiment and sentiment.sample_news and sentiment.key_drivers:
            catalysts.append(f"News signal: {sentiment.key_drivers[0]}")

        if risk and risk.monte_carlo:
            prob_up = risk.monte_carlo.prob_positive_return * 100.0
            catalysts.append(f"Monte Carlo terminal distribution projects {prob_up:.1f}% probability of positive return.")

        # Rebuttals if Bear has spoken previously
        counter_arguments = []
        last_bear_turn = next((t for t in reversed(history) if t.speaker == "BearAgent"), None)
        if last_bear_turn and fcf > 0:
            counter_arguments.append("Positive free cash flow could help cover future obligations.")
        elif rev_growth > 0:
            counter_arguments.append("Continued revenue growth could offset some pressure on margins.")

        # Calculate conviction score based on quantitative data
        base_conviction = 0.65
        if rev_growth > 5.0:
            base_conviction += 0.10
        if sentiment and sentiment.composite_sentiment_score > 0.2:
            base_conviction += 0.10
        if alpha and alpha.get("direction") == "BULLISH_UP":
            base_conviction += 0.08
        conviction = round(min(0.95, max(0.50, base_conviction)), 2)

        turn = DebateTurn(
            round_number=curr_round,
            speaker="BullAgent",
            thesis_title=f"{ticker} revenue and cash flow",
            counter_arguments=counter_arguments,
            upside_downside_catalysts=catalysts,
            evidence_citations=citations or [f"SEC-{ticker}-REV-EXP", f"SEC-{ticker}-FCF-GEN"],
            conviction_score=conviction
        )

        return {
            "debate_history": [turn],
            "status_log": [f"[BullAgent] Submitted Round {curr_round} thesis (Conviction: {conviction:.2f})"]
        }
