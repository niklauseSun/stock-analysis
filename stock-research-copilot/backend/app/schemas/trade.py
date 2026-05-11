from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.analysis import AIReportSchema
from app.schemas.text import strip_optional_text, strip_required_text

TradeSide = Literal["buy", "sell"]


class TradeRecordCreateRequest(BaseModel):
    """Request payload for manually recording one trade."""

    model_config = ConfigDict(extra="forbid")

    symbol: str = Field(min_length=1, max_length=32)
    name: str = Field(min_length=1, max_length=128)
    side: TradeSide
    price: float = Field(gt=0)
    quantity: float = Field(gt=0)
    fee: float = Field(default=0, ge=0)
    traded_at: datetime
    note: str | None = Field(default=None, max_length=1000)

    @field_validator("symbol", "name", mode="before")
    @classmethod
    def normalize_required_text(cls, value: object) -> object:
        return strip_required_text(value)

    @field_validator("note", mode="before")
    @classmethod
    def normalize_optional_text(cls, value: object) -> object:
        return strip_optional_text(value)

    @field_validator("side", mode="before")
    @classmethod
    def normalize_side(cls, value: object) -> object:
        if not isinstance(value, str):
            return value
        return value.strip().lower()


class TradeImportRequest(BaseModel):
    """JSON payload for CSV import when the client sends file text."""

    model_config = ConfigDict(extra="forbid")

    csv_content: str = Field(min_length=1, max_length=1_000_000)


class TradeRecordResponse(BaseModel):
    """Persisted trade record returned by the API."""

    model_config = ConfigDict(extra="forbid")

    id: UUID
    user_id: str
    symbol: str
    name: str
    side: TradeSide
    price: float
    quantity: float
    fee: float
    traded_at: datetime
    note: str | None
    created_at: datetime


class TradeImportResponse(BaseModel):
    """Result of a successful CSV import."""

    model_config = ConfigDict(extra="forbid")

    imported_count: int = Field(ge=0)
    records: list[TradeRecordResponse]


class ConcentrationItem(BaseModel):
    """Concentration ratio for an industry or one stock."""

    model_config = ConfigDict(extra="forbid")

    name: str
    value: float
    ratio: float


class BehaviorSignal(BaseModel):
    """Behavior review signal with conservative educational wording."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["detected", "not_detected", "placeholder"]
    detected: bool
    message: str


class TradeReviewMetrics(BaseModel):
    """Computed metrics for trade behavior review."""

    model_config = ConfigDict(extra="forbid")

    total_trades: int
    total_invested: float
    realized_pnl: float
    win_rate: float | None
    average_holding_days: float | None
    industry_concentration: list[ConcentrationItem]
    symbol_concentration: list[ConcentrationItem]
    frequent_trading: BehaviorSignal
    chase_up_sell_down: BehaviorSignal
    loss_averaging: BehaviorSignal


class TradeReviewResponse(BaseModel):
    """Trade behavior review response."""

    model_config = ConfigDict(extra="forbid")

    user_id: str
    metrics: TradeReviewMetrics
    ai_report: AIReportSchema
    generated_at: datetime
