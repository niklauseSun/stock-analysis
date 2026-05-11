import json
from typing import Protocol

from fastapi import status
from pydantic import ValidationError

from app.core.errors import AppError
from app.core.logger import get_logger
from app.providers.market_data import MarketDataProvider, MarketDataProviderError
from app.providers.market_data.mock import MockMarketDataProvider
from app.schemas.market_data import MarketDataSchema
from app.services.stock_resolver import StockResolver

logger = get_logger(__name__)


class RedisCacheClient(Protocol):
    """Small Redis subset used by MarketDataService."""

    def get(self, key: str) -> str | bytes | None:
        """Return cached value by key."""

    def setex(self, key: str, time: int, value: str) -> object:
        """Set a cached value with TTL in seconds."""


class MarketDataService:
    """Fetch and cache validated market data snapshots."""

    def __init__(
        self,
        *,
        provider: MarketDataProvider | None = None,
        redis_client: RedisCacheClient | None = None,
        cache_ttl_seconds: int = 60,
        stock_resolver: StockResolver | None = None,
    ) -> None:
        self.provider = provider or MockMarketDataProvider()
        self.redis_client = redis_client
        self.cache_ttl_seconds = cache_ttl_seconds
        self.stock_resolver = stock_resolver or StockResolver()

    def get_market_data(self, symbol: str) -> MarketDataSchema:
        """Resolve symbol, read cache, fetch provider, and validate shape."""

        stock = self.stock_resolver.resolve(symbol)
        cache_key = self._cache_key(stock.symbol)

        cached = self._get_cached_market_data(cache_key)
        if cached is not None:
            return cached

        market_data = self._fetch_and_validate(stock.symbol)
        self._set_cached_market_data(cache_key, market_data)
        return market_data

    def _fetch_and_validate(self, symbol: str) -> MarketDataSchema:
        try:
            raw_market_data = self.provider.get_market_data(symbol)
        except MarketDataProviderError as exc:
            raise self._provider_error(symbol) from exc
        except Exception as exc:
            raise self._provider_error(symbol) from exc

        try:
            market_data = MarketDataSchema.model_validate(raw_market_data)
        except ValidationError as exc:
            raise AppError(
                code="MARKET_DATA_INVALID",
                message="Market data provider returned invalid data",
                status_code=status.HTTP_502_BAD_GATEWAY,
                details={"symbol": symbol},
            ) from exc

        if market_data.symbol != symbol:
            raise AppError(
                code="MARKET_DATA_INVALID",
                message="Market data provider returned data for a different symbol",
                status_code=status.HTTP_502_BAD_GATEWAY,
                details={"expectedSymbol": symbol, "actualSymbol": market_data.symbol},
            )

        return market_data

    def _get_cached_market_data(self, cache_key: str) -> MarketDataSchema | None:
        if self.redis_client is None:
            return None

        try:
            cached_value = self.redis_client.get(cache_key)
        except Exception:
            logger.warning("Redis read failed for %s; falling back to provider", cache_key)
            return None

        if cached_value is None:
            return None

        if isinstance(cached_value, bytes):
            cached_value = cached_value.decode("utf-8")

        try:
            return MarketDataSchema.model_validate_json(cached_value)
        except ValidationError:
            logger.warning("Ignoring invalid cached market data for %s", cache_key)
            return None

    def _set_cached_market_data(self, cache_key: str, market_data: MarketDataSchema) -> None:
        if self.redis_client is None:
            return

        cache_payload = json.dumps(
            market_data.model_dump(mode="json"),
            ensure_ascii=False,
            separators=(",", ":"),
        )

        try:
            self.redis_client.setex(cache_key, self.cache_ttl_seconds, cache_payload)
        except Exception:
            logger.warning("Redis write failed for %s; response will remain uncached", cache_key)

    def _provider_error(self, symbol: str) -> AppError:
        return AppError(
            code="MARKET_DATA_PROVIDER_ERROR",
            message="Market data provider failed",
            status_code=status.HTTP_502_BAD_GATEWAY,
            details={"symbol": symbol},
        )

    def _cache_key(self, symbol: str) -> str:
        return f"market_data:{symbol}"
