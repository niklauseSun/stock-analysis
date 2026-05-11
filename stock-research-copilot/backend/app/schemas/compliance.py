from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ComplianceRiskLevel = Literal["low", "medium", "high"]


class ComplianceResult(BaseModel):
    """Compliance metadata for an LLM-generated report."""

    model_config = ConfigDict(extra="forbid")

    passed: bool
    risk_level: ComplianceRiskLevel
    matched_terms: list[str] = Field(default_factory=list)
    actions: list[str] = Field(default_factory=list)


class ComplianceReview(BaseModel):
    """Rewritten report text and its compliance result."""

    model_config = ConfigDict(extra="forbid")

    text: str
    compliance_result: ComplianceResult
