from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.announcement import AnnouncementSchema
from app.schemas.compliance import ComplianceResult
from app.schemas.market_data import MarketDataSchema
from app.schemas.news import NewsItemSchema
from app.schemas.stock import StockSchema
from app.schemas.text import strip_optional_text, strip_required_text


class StockAnalysisRequest(BaseModel):
    """Request payload for first-stage stock analysis."""

    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1, max_length=128)
    market: str | None = Field(default=None, min_length=1, max_length=16)
    report_type: str = Field(default="summary", min_length=1, max_length=64)

    @field_validator("query", "report_type", mode="before")
    @classmethod
    def normalize_required_text(cls, value: object) -> object:
        return strip_required_text(value)

    @field_validator("market", mode="before")
    @classmethod
    def normalize_optional_text(cls, value: object) -> object:
        return strip_optional_text(value)


class AIReportSchema(BaseModel):
    """AI-generated report returned to API consumers."""

    model_config = ConfigDict(extra="forbid")

    content: str
    format: Literal["markdown"] = "markdown"


class StockAnalysisResponse(BaseModel):
    """Complete response for first-stage stock analysis."""

    model_config = ConfigDict(extra="forbid")

    report_id: UUID
    stock: StockSchema
    market_data: MarketDataSchema
    news: list[NewsItemSchema]
    announcements: list[AnnouncementSchema]
    ai_report: AIReportSchema
    compliance_result: ComplianceResult
    created_at: datetime
