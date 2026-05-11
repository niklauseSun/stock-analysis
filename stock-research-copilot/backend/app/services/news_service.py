import json
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Protocol

from fastapi import status
from pydantic import TypeAdapter, ValidationError

from app.core.errors import AppError
from app.core.logger import get_logger
from app.providers.news import MockNewsProvider, NewsProvider, NewsProviderError
from app.schemas.news import NewsItemSchema
from app.services.stock_resolver import StockResolver

logger = get_logger(__name__)
NewsListAdapter = TypeAdapter(list[NewsItemSchema])


class RedisCacheClient(Protocol):
    """Small Redis subset used by NewsService."""

    def get(self, key: str) -> str | bytes | None:
        """Return cached value by key."""

    def setex(self, key: str, time: int, value: str) -> object:
        """Set a cached value with TTL in seconds."""


class NewsService:
    """Fetch, validate, filter, deduplicate, and cache stock news metadata."""

    def __init__(
        self,
        *,
        provider: NewsProvider | None = None,
        redis_client: RedisCacheClient | None = None,
        cache_ttl_seconds: int = 300,
        lookback_days: int = 7,
        max_results: int = 10,
        stock_resolver: StockResolver | None = None,
        now_func: Callable[[], datetime] | None = None,
    ) -> None:
        self.provider = provider or MockNewsProvider()
        self.redis_client = redis_client
        self.cache_ttl_seconds = cache_ttl_seconds
        self.lookback_days = lookback_days
        self.max_results = max_results
        self.stock_resolver = stock_resolver or StockResolver()
        self.now_func = now_func or (lambda: datetime.now(UTC))

    def list_news(self, symbol: str) -> list[NewsItemSchema]:
        """Return recent validated news for a stock symbol."""

        stock = self.stock_resolver.resolve(symbol)
        cache_key = self._cache_key(stock.symbol)

        cached = self._get_cached_news(cache_key)
        if cached is not None:
            return cached

        news = self._fetch_validate_and_shape(stock_symbol=stock.symbol)
        self._set_cached_news(cache_key, news)
        return news

    def _fetch_validate_and_shape(self, *, stock_symbol: str) -> list[NewsItemSchema]:
        stock = self.stock_resolver.resolve(stock_symbol)

        try:
            raw_news = list(self.provider.search_news(stock=stock))
        except NewsProviderError as exc:
            raise self._provider_error(stock.symbol) from exc
        except Exception as exc:
            raise self._provider_error(stock.symbol) from exc

        try:
            validated_news = NewsListAdapter.validate_python(raw_news)
        except ValidationError as exc:
            raise AppError(
                code="NEWS_INVALID",
                message="News provider returned invalid data",
                status_code=status.HTTP_502_BAD_GATEWAY,
                details={"symbol": stock.symbol},
            ) from exc

        return self._limit(self._dedupe(self._recent_only(validated_news)))

    def _recent_only(self, news: list[NewsItemSchema]) -> list[NewsItemSchema]:
        now = self.now_func()
        if now.tzinfo is None:
            now = now.replace(tzinfo=UTC)
        cutoff = now - timedelta(days=self.lookback_days)

        return [item for item in news if item.published_at >= cutoff]

    def _dedupe(self, news: list[NewsItemSchema]) -> list[NewsItemSchema]:
        seen: set[tuple[str, str]] = set()
        deduped: list[NewsItemSchema] = []

        for item in sorted(news, key=lambda news_item: news_item.published_at, reverse=True):
            key = (item.title.strip().casefold(), item.source.strip().casefold())
            if key in seen:
                continue
            seen.add(key)
            deduped.append(item)

        return deduped

    def _limit(self, news: list[NewsItemSchema]) -> list[NewsItemSchema]:
        return news[: self.max_results]

    def _get_cached_news(self, cache_key: str) -> list[NewsItemSchema] | None:
        if self.redis_client is None:
            return None

        try:
            cached_value = self.redis_client.get(cache_key)
        except Exception:
            logger.warning("Redis read failed for %s; falling back to news provider", cache_key)
            return None

        if cached_value is None:
            return None

        if isinstance(cached_value, bytes):
            cached_value = cached_value.decode("utf-8")

        try:
            return NewsListAdapter.validate_json(cached_value)
        except ValidationError:
            logger.warning("Ignoring invalid cached news for %s", cache_key)
            return None

    def _set_cached_news(self, cache_key: str, news: list[NewsItemSchema]) -> None:
        if self.redis_client is None:
            return

        cache_payload = json.dumps(
            [item.model_dump(mode="json") for item in news],
            ensure_ascii=False,
            separators=(",", ":"),
        )

        try:
            self.redis_client.setex(cache_key, self.cache_ttl_seconds, cache_payload)
        except Exception:
            logger.warning(
                "Redis write failed for %s; news response will remain uncached",
                cache_key,
            )

    def _provider_error(self, symbol: str) -> AppError:
        return AppError(
            code="NEWS_PROVIDER_ERROR",
            message="News provider failed",
            status_code=status.HTTP_502_BAD_GATEWAY,
            details={"symbol": symbol},
        )

    def _cache_key(self, symbol: str) -> str:
        return f"stock_news:{symbol}"
