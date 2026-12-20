"""Schemas for Fundamentals Analysis and SEC EDGAR Citations."""

from pydantic import BaseModel, Field


class MetricCitation(BaseModel):
    """Verifiable SEC EDGAR Chunk Citation Lineage."""
    filing_type: str = Field(description="SEC filing form type, e.g. 10-K or 10-Q")
    fiscal_period: str = Field(description="Fiscal period, e.g. FY2023 or Q3 2024")
    section: str = Field(description="Filing section, e.g. Item 7: MD&A, Item 8: Financial Statements")
    chunk_id: str = Field(description="Deterministic hash ID of retrieved chunk")
    verbatim_excerpt: str = Field(description="Calculation summary derived from filing facts")


class FinancialMetric(BaseModel):
    """Deterministic financial metric with source lineage."""
    name: str = Field(description="Name of financial metric, e.g. Revenue Growth, EBITDA Margin")
    value: float = Field(description="Numerical value of the metric")
    unit: str = Field(default="percentage", description="Unit of measurement: USD, percentage, ratio")
    year_over_year_growth: float | None = Field(default=None, description="YoY percentage change")
    citation: MetricCitation = Field(description="Verifiable source reference in SEC filing")


class FundamentalsReport(BaseModel):
    """Consolidated financial fundamentals report for LangGraph state."""
    ticker: str = Field(description="Stock ticker symbol")
    accession: str | None = None
    cik: str | None = None
    fiscal_year: str = Field(default="Latest", description="Primary reporting period")
    revenue_growth: FinancialMetric
    ebitda_margin: FinancialMetric | None
    debt_to_equity: FinancialMetric | None
    free_cash_flow: FinancialMetric
    valuation_commentary: str = Field(description="Summary of fundamental health, cash conversion, and balance sheet resilience")
    data_quality_score: float = Field(ge=0.0, le=1.0, default=1.0, description="Verification confidence score of parsed filing")
