from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

RiskEventType = Literal[
    "大股东减持",
    "业绩下滑",
    "亏损扩大",
    "商誉减值",
    "监管处罚",
    "问询函",
    "诉讼仲裁",
    "债务风险",
    "高管变动",
    "股权质押",
    "解禁",
    "重大重组失败",
    "行业政策风险",
]
RiskLevel = Literal["low", "medium", "high"]
RiskSourceType = Literal["news", "announcement"]


class DetectedRiskEvent(BaseModel):
    """Risk event detected by rules before persistence."""

    model_config = ConfigDict(extra="forbid")

    symbol: str
    event_type: RiskEventType
    risk_level: RiskLevel
    summary: str = Field(min_length=1)
    source_type: RiskSourceType
    source: str = Field(min_length=1)
    source_title: str = Field(min_length=1)
    source_url: HttpUrl
    published_at: datetime
    matched_keywords: list[str] = Field(default_factory=list)


class RiskEventResponse(DetectedRiskEvent):
    """Persisted risk event returned by APIs."""

    id: UUID
    created_at: datetime
