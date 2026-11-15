"""Fundamentals Agent Node for LangGraph Multi-Agent Architecture."""

import logging
from typing import Any

from src.data_pipeline.hybrid_rag import HybridFinancialRAG
from src.data_pipeline.sec_edgar import SECFilingFetcher
from src.schemas.fundamentals import FundamentalsReport
from src.schemas.state import FinAgentState

logger = logging.getLogger(__name__)


class FundamentalsAgent:
    """Extracts balance sheet, income statement, and cash flow fundamentals with citations."""

    def __init__(self, fetcher: SECFilingFetcher | None = None, rag: HybridFinancialRAG | None = None):
        self.fetcher = fetcher or SECFilingFetcher()
        self.rag = rag or HybridFinancialRAG(self.fetcher)

    def run(self, state: FinAgentState) -> dict[str, Any]:
        """Execute fundamental analysis node in LangGraph."""
        ticker = state.get("ticker", "AAPL").upper().strip()
        logger.info(f"[FundamentalsAgent] Analyzing fundamentals for {ticker}")

        report = self.fetcher.extract_fundamental_metrics(ticker)
        
        # Verify or augment commentary via RAG citations if needed
        citations = self.rag.get_citations_for_query(
            ticker, "revenue growth operating margin liquidity cash flow", top_k=2
        )
        if citations:
            report.valuation_commentary += f" SEC Filings cross-referenced: {', '.join([c.chunk_id for c in citations])}."

        return {
            "fundamentals": report,
            "status_log": [f"[FundamentalsAgent] Successfully extracted GAAP metrics for {ticker} (FY: {report.fiscal_year})"]
        }
