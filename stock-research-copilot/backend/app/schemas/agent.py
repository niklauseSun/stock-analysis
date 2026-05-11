from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.analysis import AIReportSchema
from app.schemas.announcement import AnnouncementSchema
from app.schemas.compliance import ComplianceResult
from app.schemas.financial_report import FinancialDataSchema, FinancialRatiosSchema
from app.schemas.industry_comparison import IndustryComparisonResponse
from app.schemas.market_data import MarketDataSchema
from app.schemas.news import NewsItemSchema
from app.schemas.risk_event import RiskEventResponse
from app.schemas.stock import StockSchema
from app.schemas.text import strip_optional_text, strip_required_text

StockResearchIntent = Literal["summary", "financial", "risk", "industry", "daily"]
StepStatus = Literal["success", "degraded", "skipped"]


class StockResearchAgentRequest(BaseModel):
    """Request payload for the LangGraph-based stock research agent."""

    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1, max_length=128)
    market: str | None = Field(default=None, min_length=1, max_length=16)
    report_type: StockResearchIntent | None = "summary"

    @field_validator("query", mode="before")
    @classmethod
    def normalize_required_text(cls, value: object) -> object:
        return strip_required_text(value)

    @field_validator("market", mode="before")
    @classmethod
    def normalize_optional_text(cls, value: object) -> object:
        return strip_optional_text(value)


class IntermediateStep(BaseModel):
    """Debug metadata for one graph node execution."""

    model_config = ConfigDict(extra="forbid")

    node: str
    status: StepStatus
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class NodeError(BaseModel):
    """Non-fatal node error captured for graph degradation."""

    model_config = ConfigDict(extra="forbid")

    node: str
    code: str
    message: str
    details: dict[str, Any] | None = None


class StockResearchAgentResponse(BaseModel):
    """Response returned by the LangGraph stock research workflow."""

    model_config = ConfigDict(extra="forbid")

    report_id: UUID | None = None
    intent: StockResearchIntent
    stock: StockSchema
    market_data: MarketDataSchema | None = None
    news: list[NewsItemSchema] = Field(default_factory=list)
    announcements: list[AnnouncementSchema] = Field(default_factory=list)
    financial_data: FinancialDataSchema | None = None
    financial_ratios: FinancialRatiosSchema | None = None
    industry_comparison: IndustryComparisonResponse | None = None
    risk_events: list[RiskEventResponse] = Field(default_factory=list)
    ai_report: AIReportSchema
    compliance_result: ComplianceResult
    intermediate_steps: list[IntermediateStep] = Field(default_factory=list)
    errors: list[NodeError] = Field(default_factory=list)
    created_at: datetime
