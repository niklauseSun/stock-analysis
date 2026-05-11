from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.compliance import ComplianceResult


class DailyReportContent(BaseModel):
    """Markdown report body and generation metadata stored as JSON."""

    model_config = ConfigDict(extra="forbid")

    content: str
    format: Literal["markdown"] = "markdown"
    sections: list[str] = Field(default_factory=list)
    stock_count: int = Field(ge=0)
    source_warnings: list[str] = Field(default_factory=list)
    compliance_result: ComplianceResult


class DailyReportResponse(BaseModel):
    """API response for a persisted watchlist daily report."""

    model_config = ConfigDict(extra="forbid")

    id: UUID
    user_id: str
    report_date: date
    content: DailyReportContent
    model_name: str
    created_at: datetime
