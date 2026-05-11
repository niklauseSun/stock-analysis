from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class MarketDataSchema(BaseModel):
    """Validated market data snapshot returned to API consumers and report builders."""

    model_config = ConfigDict(extra="forbid")

    symbol: str
    price: float = Field(ge=0)
    change: float
    change_percent: float
    open: float = Field(ge=0)
    high: float = Field(ge=0)
    low: float = Field(ge=0)
    volume: int = Field(ge=0)
    turnover: float = Field(ge=0)
    market_cap: float = Field(ge=0)
    pe: float
    pb: float
    industry: str
    source: str = Field(min_length=1)
    as_of: datetime
