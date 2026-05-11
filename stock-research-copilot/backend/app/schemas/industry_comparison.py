from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.analysis import AIReportSchema
from app.schemas.compliance import ComplianceResult
from app.schemas.stock import StockSchema


class IndustryComparisonMetrics(BaseModel):
    """Comparable metrics for one stock in an industry peer set."""

    model_config = ConfigDict(extra="forbid")

    market_cap: float | None = Field(default=None, ge=0)
    revenue: float | None = Field(default=None, ge=0)
    net_profit: float | None = None
    gross_margin: float | None = None
    net_margin: float | None = None
    roe: float | None = None
    pe: float | None = None
    pb: float | None = None
    revenue_yoy: float | None = None
    net_profit_yoy: float | None = None
    return_1m: float | None = None
    return_1y: float | None = None


class IndustryComparisonItem(BaseModel):
    """One target or peer row in the industry comparison response."""

    model_config = ConfigDict(extra="forbid")

    stock: StockSchema
    industry: str
    is_target: bool = False
    metrics: IndustryComparisonMetrics
    data_quality_notes: list[str] = Field(default_factory=list)
    source: str = Field(min_length=1)


class IndustryComparisonResponse(BaseModel):
    """API response for relative industry comparison."""

    model_config = ConfigDict(extra="forbid")

    stock: StockSchema
    industry: str
    comparison: list[IndustryComparisonItem]
    ai_summary: AIReportSchema
    compliance_result: ComplianceResult
    generated_at: datetime
