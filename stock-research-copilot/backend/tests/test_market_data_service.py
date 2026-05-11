from typing import Any

import pytest

from app.core.errors import AppError
from app.schemas.market_data import MarketDataSchema
from app.services.market_data_service import MarketDataService


class FakeRedis:
    def __init__(self) -> None:
        self.values: dict[str, str] = {}
        self.ttls: dict[str, int] = {}

    def get(self, key: str) -> str | None:
        return self.values.get(key)

    def setex(self, key: str, time: int, value: str) -> bool:
        self.values[key] = value
        self.ttls[key] = time
        return True


class CountingProvider:
    def __init__(self) -> None:
        self.calls = 0

    def get_market_data(self, symbol: str) -> dict[str, Any]:
        self.calls += 1
        return {
            "symbol": symbol,
            "price": 238.5,
            "change": 3.2,
            "change_percent": 1.36,
            "open": 235.1,
            "high": 240.2,
            "low": 233.8,
            "volume": 12000000,
            "turnover": 2860000000,
            "market_cap": 690000000000,
            "pe": 24.5,
            "pb": 4.2,
            "industry": "汽车整车",
            "source": "Test Market Data",
            "as_of": "2026-05-09T15:00:00+08:00",
        }


class FailingProvider:
    def get_market_data(self, symbol: str) -> dict[str, Any]:
        raise RuntimeError(f"provider failed for {symbol}")


def test_market_data_service_returns_validated_market_data() -> None:
    service = MarketDataService(provider=CountingProvider(), redis_client=FakeRedis())

    market_data = service.get_market_data("002594")

    assert isinstance(market_data, MarketDataSchema)
    assert market_data.symbol == "002594.SZ"
    assert market_data.price == 238.5
    assert market_data.industry == "汽车整车"


def test_market_data_service_uses_redis_cache() -> None:
    provider = CountingProvider()
    redis_client = FakeRedis()
    service = MarketDataService(
        provider=provider,
        redis_client=redis_client,
        cache_ttl_seconds=60,
    )

    first = service.get_market_data("002594")
    second = service.get_market_data("002594.SZ")

    assert first == second
    assert provider.calls == 1
    assert redis_client.ttls["market_data:002594.SZ"] == 60


def test_market_data_service_wraps_provider_failure() -> None:
    service = MarketDataService(provider=FailingProvider(), redis_client=FakeRedis())

    with pytest.raises(AppError) as exc_info:
        service.get_market_data("NVDA")

    assert exc_info.value.code == "MARKET_DATA_PROVIDER_ERROR"
    assert exc_info.value.status_code == 502


def test_market_data_service_rejects_unverified_provider_shape() -> None:
    class InvalidProvider:
        def get_market_data(self, symbol: str) -> dict[str, Any]:
            return {"symbol": symbol, "price": "not-a-number"}

    service = MarketDataService(provider=InvalidProvider(), redis_client=FakeRedis())

    with pytest.raises(AppError) as exc_info:
        service.get_market_data("NVDA")

    assert exc_info.value.code == "MARKET_DATA_INVALID"
