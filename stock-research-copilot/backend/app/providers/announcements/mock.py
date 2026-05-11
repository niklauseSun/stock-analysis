from collections.abc import Mapping, Sequence
from typing import Any

from app.providers.announcements.base import AnnouncementProvider
from app.schemas.stock import StockSchema

MOCK_ANNOUNCEMENTS: tuple[dict[str, Any], ...] = (
    {
        "title": "2025年年度报告",
        "published_at": "2026-04-28T18:00:00+08:00",
        "url": "https://example.com/announcement/byd-annual",
        "summary": "比亚迪发布2025年年度报告，披露经营情况与财务数据。",
        "symbols": ["002594.SZ"],
        "names": ["比亚迪"],
    },
    {
        "title": "2026年第一季度报告",
        "published_at": "2026-04-26T18:00:00+08:00",
        "url": "https://example.com/announcement/byd-q1",
        "summary": "比亚迪发布2026年第一季度报告。",
        "symbols": ["002594.SZ"],
        "names": ["比亚迪"],
    },
    {
        "title": "关于回购公司股份的公告",
        "published_at": "2026-04-20T18:00:00+08:00",
        "url": "https://example.com/announcement/byd-buyback",
        "summary": "比亚迪披露股份回购事项。",
        "symbols": ["002594.SZ"],
        "names": ["比亚迪"],
    },
    {
        "title": "关于收到监管问询函的公告",
        "published_at": "2026-04-18T18:00:00+08:00",
        "url": "https://example.com/announcement/byd-inquiry",
        "summary": "公司收到交易所问询函，后续将按要求回复。",
        "symbols": ["002594.SZ"],
        "names": ["比亚迪"],
    },
    {
        "title": "股东减持股份计划公告",
        "published_at": "2026-04-17T18:00:00+08:00",
        "url": "https://example.com/announcement/byd-reduce",
        "summary": "持股 5% 以上股东披露拟减持计划。",
        "symbols": ["002594.SZ"],
        "names": ["比亚迪"],
    },
    {
        "title": "2025年年度报告",
        "published_at": "2026-04-28T18:00:00+08:00",
        "url": "https://example.com/announcement/maotai-annual",
        "summary": "贵州茅台发布2025年年度报告。",
        "symbols": ["600519.SH"],
        "names": ["贵州茅台"],
    },
    {
        "title": "Form 10-K Annual Report",
        "published_at": "2026-03-20T16:00:00-04:00",
        "url": "https://example.com/announcement/nvda-10k",
        "summary": "NVIDIA files its annual report with selected business updates.",
        "symbols": ["NVDA"],
        "names": ["英伟达", "NVIDIA"],
    },
    {
        "title": "腾讯控股年度业绩公告",
        "published_at": "2026-03-18T18:00:00+08:00",
        "url": "https://example.com/announcement/tencent-results",
        "summary": "腾讯控股披露年度业绩公告。",
        "symbols": ["0700.HK"],
        "names": ["腾讯", "腾讯控股"],
    },
    {
        "title": "旧公告不应进入默认窗口",
        "published_at": "2025-12-31T18:00:00+08:00",
        "url": "https://example.com/announcement/old",
        "summary": "这条公告超过默认 90 天窗口。",
        "symbols": ["002594.SZ"],
        "names": ["比亚迪"],
    },
)


class MockAnnouncementProvider(AnnouncementProvider):
    """Deterministic in-memory announcement provider for MVP development."""

    def list_announcements(self, *, stock: StockSchema) -> Sequence[Mapping[str, Any]]:
        stock_terms = {stock.symbol.casefold(), stock.name.casefold()}
        results: list[dict[str, Any]] = []

        for item in MOCK_ANNOUNCEMENTS:
            item_terms = {
                str(term).casefold()
                for term in [*item.get("symbols", []), *item.get("names", [])]
            }
            if stock_terms & item_terms:
                clean_item = {
                    "title": item["title"],
                    "published_at": item["published_at"],
                    "url": item["url"],
                    "summary": item["summary"],
                    "source": "Mock Announcement",
                }
                results.append(clean_item)

        return results
