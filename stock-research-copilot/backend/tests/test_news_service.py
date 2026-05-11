from datetime import datetime
from typing import Any

import pytest

from app.core.errors import AppError
from app.schemas.news import NewsItemSchema
from app.schemas.stock import StockSchema
from app.services.news_service import NewsService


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


class CountingNewsProvider:
    def __init__(self) -> None:
        self.calls = 0
        self.last_stock: StockSchema | None = None

    def search_news(self, *, stock: StockSchema) -> list[dict[str, Any]]:
        self.calls += 1
        self.last_stock = stock
        return [
            {
                "title": "比亚迪发布新车型",
                "summary": "比亚迪发布新能源车型，市场关注后续交付节奏。",
                "source": "Mock News",
                "published_at": "2026-05-09T10:30:00+08:00",
                "url": "https://example.com/news/1",
                "keywords": [stock.name, stock.symbol],
                "sentiment": "neutral",
            },
            {
                "title": "比亚迪发布新车型",
                "summary": "同源重复新闻，应按 title + source 去重。",
                "source": "Mock News",
                "published_at": "2026-05-09T10:00:00+08:00",
                "url": "https://example.com/news/duplicate",
                "keywords": [stock.name],
                "sentiment": "neutral",
            },
            {
                "title": "比亚迪供应链动态",
                "summary": "供应链消息引发投资者关注。",
                "source": "Mock News",
                "published_at": "2026-05-04T09:00:00+08:00",
                "url": "https://example.com/news/2",
                "keywords": [stock.symbol],
                "sentiment": "neutral",
            },
            {
                "title": "旧新闻不应返回",
                "summary": "这条新闻超过 7 天窗口。",
                "source": "Mock News",
                "published_at": "2026-04-20T09:00:00+08:00",
                "url": "https://example.com/news/old",
                "keywords": [stock.name],
                "sentiment": "neutral",
            },
        ]


class ManyNewsProvider:
    def search_news(self, *, stock: StockSchema) -> list[dict[str, Any]]:
        return [
            {
                "title": f"{stock.name} 新闻 {index}",
                "summary": "新闻摘要",
                "source": "Mock News",
                "published_at": f"2026-05-09T{10 + index % 10:02d}:00:00+08:00",
                "url": f"https://example.com/news/{index}",
                "keywords": [stock.name],
                "sentiment": "neutral",
            }
            for index in range(12)
        ]


class FailingNewsProvider:
    def search_news(self, *, stock: StockSchema) -> list[dict[str, Any]]:
        raise RuntimeError(f"provider failed for {stock.symbol}")


def fixed_now() -> datetime:
    return datetime.fromisoformat("2026-05-09T12:00:00+08:00")


def test_news_service_returns_recent_deduped_news_and_uses_stock_context() -> None:
    provider = CountingNewsProvider()
    service = NewsService(provider=provider, redis_client=FakeRedis(), now_func=fixed_now)

    news = service.list_news("002594")

    assert all(isinstance(item, NewsItemSchema) for item in news)
    assert [item.title for item in news] == ["比亚迪发布新车型", "比亚迪供应链动态"]
    assert provider.last_stock is not None
    assert provider.last_stock.symbol == "002594.SZ"
    assert provider.last_stock.name == "比亚迪"


def test_news_service_limits_to_10_items() -> None:
    service = NewsService(provider=ManyNewsProvider(), redis_client=FakeRedis(), now_func=fixed_now)

    news = service.list_news("002594")

    assert len(news) == 10


def test_news_service_uses_redis_cache() -> None:
    provider = CountingNewsProvider()
    redis_client = FakeRedis()
    service = NewsService(
        provider=provider,
        redis_client=redis_client,
        cache_ttl_seconds=120,
        now_func=fixed_now,
    )

    first = service.list_news("002594")
    second = service.list_news("002594.SZ")

    assert first == second
    assert provider.calls == 1
    assert redis_client.ttls["stock_news:002594.SZ"] == 120


def test_news_service_wraps_provider_failure() -> None:
    service = NewsService(
        provider=FailingNewsProvider(),
        redis_client=FakeRedis(),
        now_func=fixed_now,
    )

    with pytest.raises(AppError) as exc_info:
        service.list_news("NVDA")

    assert exc_info.value.code == "NEWS_PROVIDER_ERROR"
    assert exc_info.value.status_code == 502


def test_news_service_rejects_unverified_provider_shape() -> None:
    class InvalidNewsProvider:
        def search_news(self, *, stock: StockSchema) -> list[dict[str, Any]]:
            return [{"title": "missing required fields"}]

    service = NewsService(
        provider=InvalidNewsProvider(),
        redis_client=FakeRedis(),
        now_func=fixed_now,
    )

    with pytest.raises(AppError) as exc_info:
        service.list_news("NVDA")

    assert exc_info.value.code == "NEWS_INVALID"
