"""LangGraph Multi-Agent Orchestration Graph.

Implements Pillars 1 & 2 of FinAgent 2.0:
- Parallel execution of Fundamentals, Sentiment, and Risk/Alpha agents
- Cyclic adversarial debate loop between BullAgent and BearAgent
- Arbiter synthesis and dynamic portfolio verdict
"""

import logging
from typing import Any, Literal

from langgraph.graph import END, START, StateGraph

from src.agents.arbiter_agent import ArbiterAgent
from src.agents.bear_agent import BearAgent
from src.agents.bull_agent import BullAgent
from src.agents.fundamentals_agent import FundamentalsAgent
from src.agents.risk_agent import QuantitativeRiskAgent
from src.agents.sentiment_agent import MarketSentimentAgent
from src.schemas.state import FinAgentState

logger = logging.getLogger(__name__)


def create_finagent_graph() -> Any:
    """Build and compile the LangGraph multi-agent state machine."""
    workflow = StateGraph(FinAgentState)

    # Initialize agent instances
    fundamentals_agent = FundamentalsAgent()
    sentiment_agent = MarketSentimentAgent()
    risk_agent = QuantitativeRiskAgent()
    bull_agent = BullAgent()
    bear_agent = BearAgent()
    arbiter_agent = ArbiterAgent()

    # Define Node Wrappers
    def fundamentals_node(state: FinAgentState) -> dict[str, Any]:
        return fundamentals_agent.run(state)

    def sentiment_node(state: FinAgentState) -> dict[str, Any]:
        return sentiment_agent.run(state)

    def risk_node(state: FinAgentState) -> dict[str, Any]:
        return risk_agent.run(state)

    def bull_node(state: FinAgentState) -> dict[str, Any]:
        return bull_agent.run(state)

    def bear_node(state: FinAgentState) -> dict[str, Any]:
        return bear_agent.run(state)

    def arbiter_node(state: FinAgentState) -> dict[str, Any]:
        return arbiter_agent.run(state)

    # Add Nodes to Graph
    workflow.add_node("fundamentals_node", fundamentals_node)
    workflow.add_node("sentiment_node", sentiment_node)
    workflow.add_node("risk_node", risk_node)
    workflow.add_node("bull_node", bull_node)
    workflow.add_node("bear_node", bear_node)
    workflow.add_node("arbiter_node", arbiter_node)

    # Parallel Data & Analysis Ingestion
    workflow.add_edge(START, "fundamentals_node")
    workflow.add_edge(START, "sentiment_node")
    workflow.add_edge(START, "risk_node")

    # Funnel into Adversarial Debate
    workflow.add_edge("fundamentals_node", "bull_node")
    workflow.add_edge("sentiment_node", "bull_node")
    workflow.add_edge("risk_node", "bull_node")

    workflow.add_edge("bull_node", "bear_node")

    # Conditional Routing for Cyclic Debate
    def should_continue_debate(state: FinAgentState) -> Literal["bull_node", "arbiter_node"]:
        curr_round = state.get("debate_round", 1)
        max_rounds = state.get("max_debate_rounds", 2)
        if curr_round <= max_rounds:
            logger.info(f"Continuing debate: Round {curr_round} <= Max {max_rounds}")
            return "bull_node"
        logger.info(f"Debate concluded after {curr_round - 1} rounds. Routing to Arbiter.")
        return "arbiter_node"

    workflow.add_conditional_edges(
        "bear_node",
        should_continue_debate,
        {
            "bull_node": "bull_node",
            "arbiter_node": "arbiter_node",
        }
    )

    workflow.add_edge("arbiter_node", END)

    compiled_graph = workflow.compile()
    return compiled_graph


def run_finagent_pipeline(
    ticker: str,
    horizon: str = "12m",
    risk_profile: str = "Moderate",
    max_debate_rounds: int = 2
) -> FinAgentState:
    """Execute end-to-end FinAgent 2.0 multi-agent research and debate pipeline."""
    graph = create_finagent_graph()

    initial_state: FinAgentState = {
        "ticker": ticker.upper().strip(),
        "horizon": horizon,
        "risk_profile": risk_profile,
        "fundamentals": None,
        "risk_metrics": None,
        "sentiment": None,
        "ml_direction_signal": None,
        "debate_history": [],
        "debate_round": 1,
        "max_debate_rounds": max_debate_rounds,
        "final_verdict": None,
        "status_log": [f"Initiated FinAgent 2.0 multi-agent session for {ticker.upper()}"],
        "error": None
    }

    final_state = graph.invoke(initial_state)
    return final_state
