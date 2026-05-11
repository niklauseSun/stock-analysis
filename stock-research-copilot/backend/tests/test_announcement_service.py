from datetime import datetime
from typing import Any

import pytest

from app.core.errors import AppError
from app.schemas.announcement import AnnouncementSchema
from app.schemas.stock import StockSchema
from app.services.announcement_service import AnnouncementService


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


class ClassificationProvider:
    def __init__(self) -> None:
        self.calls = 0
        self.last_stock: StockSchema | None = None

    def list_announcements(self, *, stock: StockSchema) -> list[dict[str, Any]]:
        self.calls += 1
        self.last_stock = stock
        return [
            {
                "title": "2025年年度报告",
                "published_at": "2026-04-28T18:00:00+08:00",
                "url": "https://example.com/announcement/annual",
                "summary": "公司发布年度报告。",
                "source": "Test Announcement",
            },
            {
                "title": "2026年第一季度报告",
                "published_at": "2026-04-25T18:00:00+08:00",
                "url": "https://example.com/announcement/q1",
                "summary": "公司发布季度报告。",
                "source": "Test Announcement",
            },
            {
                "title": "2025年半年度报告",
                "published_at": "2026-04-20T18:00:00+08:00",
                "url": "https://example.com/announcement/h1",
                "summary": "公司发布半年度报告。",
                "source": "Test Announcement",
            },
            {
                "title": "2026年业绩预告",
                "published_at": "2026-04-19T18:00:00+08:00",
                "url": "https://example.com/announcement/forecast",
                "summary": "公司发布业绩预告。",
                "source": "Test Announcement",
            },
            {
                "title": "股东减持股份计划公告",
                "published_at": "2026-04-18T18:00:00+08:00",
                "url": "https://example.com/announcement/reduce",
                "summary": "股东披露减持计划。",
                "source": "Test Announcement",
            },
            {
                "title": "关于回购公司股份的公告",
                "published_at": "2026-04-17T18:00:00+08:00",
                "url": "https://example.com/announcement/buyback",
                "summary": "公司披露股份回购事项。",
                "source": "Test Announcement",
            },
            {
                "title": "年度分红实施公告",
                "published_at": "2026-04-16T18:00:00+08:00",
                "url": "https://example.com/announcement/dividend",
                "summary": "公司披露分红安排。",
                "source": "Test Announcement",
            },
            {
                "title": "关于收到监管问询函的公告",
                "published_at": "2026-04-15T18:00:00+08:00",
                "url": "https://example.com/announcement/regulatory",
                "summary": "公司收到监管问询函。",
                "source": "Test Announcement",
            },
            {
                "title": "关于重大诉讼的公告",
                "published_at": "2026-04-14T18:00:00+08:00",
                "url": "https://example.com/announcement/litigation",
                "summary": "公司披露诉讼事项。",
                "source": "Test Announcement",
            },
            {
                "title": "日常经营合同公告",
                "published_at": "2026-04-13T18:00:00+08:00",
                "url": "https://example.com/announcement/other",
                "summary": "公司披露日常经营事项。",
                "source": "Test Announcement",
            },
        ]


class LookbackProvider:
    def list_announcements(self, *, stock: StockSchema) -> list[dict[str, Any]]:
        return [
            {
                "title": "30天内公告",
                "published_at": "2026-05-01T18:00:00+08:00",
                "url": "https://example.com/announcement/recent",
                "summary": "近期公告。",
                "source": "Test Announcement",
            },
            {
                "title": "90天内公告",
                "published_at": "2026-02-15T18:00:00+08:00",
                "url": "https://example.com/announcement/mid",
                "summary": "九十天内公告。",
                "source": "Test Announcement",
            },
            {
                "title": "90天外公告",
                "published_at": "2026-01-01T18:00:00+08:00",
                "url": "https://example.com/announcement/old",
                "summary": "过旧公告。",
                "source": "Test Announcement",
            },
        ]


class ManyAnnouncementProvider:
    def list_announcements(self, *, stock: StockSchema) -> list[dict[str, Any]]:
        return [
            {
                "title": f"{stock.name} 公告 {index}",
                "published_at": f"2026-05-{9 - index % 5:02d}T18:00:00+08:00",
                "url": f"https://example.com/announcement/{index}",
                "summary": "公告摘要。",
                "source": "Test Announcement",
            }
            for index in range(15)
        ]


class FailingAnnouncementProvider:
    def list_announcements(self, *, stock: StockSchema) -> list[dict[str, Any]]:
        raise RuntimeError(f"provider failed for {stock.symbol}")


def fixed_now() -> datetime:
    return datetime.fromisoformat("2026-05-09T12:00:00+08:00")


def test_announcement_service_classifies_types_and_importance() -> None:
    provider = ClassificationProvider()
    service = AnnouncementService(provider=provider, redis_client=FakeRedis(), now_func=fixed_now)

    announcements = service.list_announcements("002594")

    assert all(isinstance(item, AnnouncementSchema) for item in announcements)
    assert [item.type for item in announcements] == [
        "财报",
        "财报",
        "财报",
        "业绩",
        "减持",
        "回购",
        "分红",
        "监管",
        "诉讼",
        "其他",
    ]
    assert [item.is_important for item in announcements] == [
        True,
        True,
        True,
        True,
        True,
        True,
        True,
        True,
        True,
        False,
    ]
    assert provider.last_stock is not None
    assert provider.last_stock.symbol == "002594.SZ"


def test_announcement_service_supports_30_to_90_day_lookback() -> None:
    service_30 = AnnouncementService(
        provider=LookbackProvider(),
        redis_client=FakeRedis(),
        lookback_days=30,
        now_func=fixed_now,
    )
    service_90 = AnnouncementService(
        provider=LookbackProvider(),
        redis_client=FakeRedis(),
        lookback_days=90,
        now_func=fixed_now,
    )

    assert [item.title for item in service_30.list_announcements("002594")] == ["30天内公告"]
    assert [item.title for item in service_90.list_announcements("002594")] == [
        "30天内公告",
        "90天内公告",
    ]


def test_announcement_service_rejects_invalid_lookback_days() -> None:
    with pytest.raises(AppError) as exc_info:
        AnnouncementService(lookback_days=7)

    assert exc_info.value.code == "ANNOUNCEMENT_LOOKBACK_INVALID"


def test_announcement_service_limits_to_10_items() -> None:
    service = AnnouncementService(
        provider=ManyAnnouncementProvider(),
        redis_client=FakeRedis(),
        now_func=fixed_now,
    )

    assert len(service.list_announcements("002594")) == 10


def test_announcement_service_uses_redis_cache() -> None:
    provider = ClassificationProvider()
    redis_client = FakeRedis()
    service = AnnouncementService(
        provider=provider,
        redis_client=redis_client,
        cache_ttl_seconds=180,
        lookback_days=90,
        now_func=fixed_now,
    )

    first = service.list_announcements("002594")
    second = service.list_announcements("002594.SZ")

    assert first == second
    assert provider.calls == 1
    assert redis_client.ttls["stock_announcements:002594.SZ:90"] == 180


def test_announcement_service_wraps_provider_failure() -> None:
    service = AnnouncementService(
        provider=FailingAnnouncementProvider(),
        redis_client=FakeRedis(),
        now_func=fixed_now,
    )

    with pytest.raises(AppError) as exc_info:
        service.list_announcements("NVDA")

    assert exc_info.value.code == "ANNOUNCEMENT_PROVIDER_ERROR"
    assert exc_info.value.status_code == 502


def test_announcement_service_rejects_unverified_provider_shape() -> None:
    class InvalidAnnouncementProvider:
        def list_announcements(self, *, stock: StockSchema) -> list[dict[str, Any]]:
            return [{"title": "missing required fields"}]

    service = AnnouncementService(
        provider=InvalidAnnouncementProvider(),
        redis_client=FakeRedis(),
        now_func=fixed_now,
    )

    with pytest.raises(AppError) as exc_info:
        service.list_announcements("NVDA")

    assert exc_info.value.code == "ANNOUNCEMENT_INVALID"
