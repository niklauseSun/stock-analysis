import json
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Protocol

from fastapi import status
from pydantic import TypeAdapter, ValidationError

from app.core.errors import AppError
from app.core.logger import get_logger
from app.providers.announcements import (
    AnnouncementProvider,
    AnnouncementProviderError,
    MockAnnouncementProvider,
)
from app.schemas.announcement import AnnouncementSchema, AnnouncementType, RawAnnouncementSchema
from app.services.stock_resolver import StockResolver

logger = get_logger(__name__)
RawAnnouncementListAdapter = TypeAdapter(list[RawAnnouncementSchema])
AnnouncementListAdapter = TypeAdapter(list[AnnouncementSchema])


class RedisCacheClient(Protocol):
    """Small Redis subset used by AnnouncementService."""

    def get(self, key: str) -> str | bytes | None:
        """Return cached value by key."""

    def setex(self, key: str, time: int, value: str) -> object:
        """Set a cached value with TTL in seconds."""


class AnnouncementService:
    """Fetch, classify, filter, and cache stock announcement metadata."""

    def __init__(
        self,
        *,
        provider: AnnouncementProvider | None = None,
        redis_client: RedisCacheClient | None = None,
        cache_ttl_seconds: int = 300,
        lookback_days: int = 90,
        max_results: int = 10,
        stock_resolver: StockResolver | None = None,
        now_func: Callable[[], datetime] | None = None,
    ) -> None:
        if lookback_days < 30 or lookback_days > 90:
            raise AppError(
                code="ANNOUNCEMENT_LOOKBACK_INVALID",
                message="Announcement lookback_days must be between 30 and 90",
                status_code=422,
                details={"lookbackDays": lookback_days},
            )

        self.provider = provider or MockAnnouncementProvider()
        self.redis_client = redis_client
        self.cache_ttl_seconds = cache_ttl_seconds
        self.lookback_days = lookback_days
        self.max_results = max_results
        self.stock_resolver = stock_resolver or StockResolver()
        self.now_func = now_func or (lambda: datetime.now(UTC))

    def list_announcements(self, symbol: str) -> list[AnnouncementSchema]:
        """Return recent classified announcements for a stock symbol."""

        stock = self.stock_resolver.resolve(symbol)
        cache_key = self._cache_key(stock.symbol)

        cached = self._get_cached_announcements(cache_key)
        if cached is not None:
            return cached

        announcements = self._fetch_validate_and_shape(stock_symbol=stock.symbol)
        self._set_cached_announcements(cache_key, announcements)
        return announcements

    def _fetch_validate_and_shape(self, *, stock_symbol: str) -> list[AnnouncementSchema]:
        stock = self.stock_resolver.resolve(stock_symbol)

        try:
            raw_announcements = list(self.provider.list_announcements(stock=stock))
        except AnnouncementProviderError as exc:
            raise self._provider_error(stock.symbol) from exc
        except Exception as exc:
            raise self._provider_error(stock.symbol) from exc

        try:
            validated_raw = RawAnnouncementListAdapter.validate_python(raw_announcements)
        except ValidationError as exc:
            raise AppError(
                code="ANNOUNCEMENT_INVALID",
                message="Announcement provider returned invalid data",
                status_code=status.HTTP_502_BAD_GATEWAY,
                details={"symbol": stock.symbol},
            ) from exc

        classified = [self._classify(item) for item in validated_raw]
        recent = self._recent_only(classified)
        sorted_recent = sorted(recent, key=lambda item: item.published_at, reverse=True)
        return sorted_recent[: self.max_results]

    def _classify(self, item: RawAnnouncementSchema) -> AnnouncementSchema:
        announcement_type = self._classify_type(item.title)
        return AnnouncementSchema(
            title=item.title,
            type=announcement_type,
            published_at=item.published_at,
            url=item.url,
            summary=item.summary,
            source=item.source,
            is_important=self._is_important(title=item.title, announcement_type=announcement_type),
        )

    def _classify_type(self, title: str) -> AnnouncementType:
        rules: tuple[tuple[tuple[str, ...], AnnouncementType], ...] = (
            (("年度报告", "季度报告", "半年度报告"), "财报"),
            (("业绩预告", "业绩快报"), "业绩"),
            (("减持",), "减持"),
            (("回购",), "回购"),
            (("分红",), "分红"),
            (("问询函", "监管", "处罚"), "监管"),
            (("诉讼", "仲裁"), "诉讼"),
        )

        for keywords, announcement_type in rules:
            if any(keyword in title for keyword in keywords):
                return announcement_type

        return "其他"

    def _is_important(self, *, title: str, announcement_type: AnnouncementType) -> bool:
        return announcement_type != "其他" or "重大" in title

    def _recent_only(self, announcements: list[AnnouncementSchema]) -> list[AnnouncementSchema]:
        now = self.now_func()
        if now.tzinfo is None:
            now = now.replace(tzinfo=UTC)
        cutoff = now - timedelta(days=self.lookback_days)

        return [item for item in announcements if item.published_at >= cutoff]

    def _get_cached_announcements(self, cache_key: str) -> list[AnnouncementSchema] | None:
        if self.redis_client is None:
            return None

        try:
            cached_value = self.redis_client.get(cache_key)
        except Exception:
            logger.warning(
                "Redis read failed for %s; falling back to announcement provider",
                cache_key,
            )
            return None

        if cached_value is None:
            return None

        if isinstance(cached_value, bytes):
            cached_value = cached_value.decode("utf-8")

        try:
            return AnnouncementListAdapter.validate_json(cached_value)
        except ValidationError:
            logger.warning("Ignoring invalid cached announcements for %s", cache_key)
            return None

    def _set_cached_announcements(
        self,
        cache_key: str,
        announcements: list[AnnouncementSchema],
    ) -> None:
        if self.redis_client is None:
            return

        cache_payload = json.dumps(
            [item.model_dump(mode="json") for item in announcements],
            ensure_ascii=False,
            separators=(",", ":"),
        )

        try:
            self.redis_client.setex(cache_key, self.cache_ttl_seconds, cache_payload)
        except Exception:
            logger.warning(
                "Redis write failed for %s; announcement response will remain uncached",
                cache_key,
            )

    def _provider_error(self, symbol: str) -> AppError:
        return AppError(
            code="ANNOUNCEMENT_PROVIDER_ERROR",
            message="Announcement provider failed",
            status_code=status.HTTP_502_BAD_GATEWAY,
            details={"symbol": symbol},
        )

    def _cache_key(self, symbol: str) -> str:
        return f"stock_announcements:{symbol}:{self.lookback_days}"
