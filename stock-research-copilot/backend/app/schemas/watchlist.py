from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.market_data import MarketDataSchema
from app.schemas.stock import StockSchema
from app.schemas.text import strip_optional_text, strip_required_text


class WatchlistCreateRequest(BaseModel):
    """Request payload for adding a stock to the mock user's watchlist."""

    model_config = ConfigDict(extra="forbid")

    symbol: str = Field(min_length=1, max_length=128)
    group_name: str = Field(default="默认", min_length=1, max_length=64)
    note: str | None = Field(default=None, max_length=500)

    @field_validator("symbol", "group_name", mode="before")
    @classmethod
    def normalize_required_text(cls, value: object) -> object:
        return strip_required_text(value)

    @field_validator("note", mode="before")
    @classmethod
    def normalize_optional_text(cls, value: object) -> object:
        return strip_optional_text(value)


class WatchlistItemResponse(BaseModel):
    """Watchlist item enriched with stock metadata and a market data snapshot."""

    model_config = ConfigDict(extra="forbid")

    id: UUID
    user_id: str
    symbol: str
    group_name: str
    note: str | None
    created_at: datetime
    stock: StockSchema
    market_data: MarketDataSchema
    risk_label: str = "待评估"
