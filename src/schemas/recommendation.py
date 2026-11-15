"""Schemas for Adversarial Bull/Bear Debate and Arbiter Verdicts."""

from typing import Literal
from pydantic import BaseModel, Field


class DebateTurn(BaseModel):
    """An individual round in the Bull vs Bear adversarial debate."""
    round_number: int
    speaker: Literal["BullAgent", "BearAgent"]
    thesis_title: str
    counter_arguments: list[str] = Field(description="Direct refutations of opponent's previous thesis")
    upside_downside_catalysts: list[str] = Field(description="Quantifiable catalysts supporting the stance")
    evidence_citations: list[str] = Field(description="Referenced SEC chunk IDs or financial figures")
    conviction_score: float = Field(ge=0.0, le=1.0, description="Speaker conviction level (0.0 to 1.0)")


class FinalRecommendation(BaseModel):
    """Arbiter synthesis, consensus resolution, and dynamic portfolio sizing."""
    ticker: str
    action: Literal["STRONG_BUY", "BUY", "HOLD", "SELL", "STRONG_SELL"]
    target_allocation_pct: float = Field(ge=0.0, le=100.0, description="Recommended portfolio sizing percentage")
    confidence_score: float = Field(ge=0.0, le=1.0, description="Arbiter statistical confidence in verdict")
    risk_posture: Literal["Aggressive", "Moderate", "Conservative", "Defensive"]
    synthesis_summary: str = Field(description="Executive rationale reconciling Bull vs Bear points")
    bull_case_summary: str = Field(description="Core upside drivers evaluated by Arbiter")
    bear_case_summary: str = Field(description="Core downside vulnerabilities evaluated by Arbiter")
    key_risks_to_monitor: list[str] = Field(description="Monitoring thresholds that would invalidate the thesis")
    ml_direction_prediction: str | None = Field(default=None, description="Trained ML model return direction signal")
