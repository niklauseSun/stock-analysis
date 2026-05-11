from pydantic import BaseModel, ConfigDict


class StockSchema(BaseModel):
    """Standard stock object returned by the resolver."""

    model_config = ConfigDict(frozen=True)

    symbol: str
    name: str
    market: str
    exchange: str
    currency: str
