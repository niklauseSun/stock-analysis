from collections.abc import Mapping, Sequence
from typing import Any

from app.providers.news.base import NewsProvider
from app.schemas.stock import StockSchema

MOCK_NEWS: tuple[dict[str, Any], ...] = (
    {
        "title": "比亚迪发布新车型",
        "summary": "比亚迪发布新车型并披露智能化配置，市场关注后续销量表现。",
        "source": "Mock News",
        "published_at": "2026-05-09T10:30:00+08:00",
        "url": "https://example.com/news/byd-1",
        "keywords": ["比亚迪", "002594.SZ", "新能源车"],
        "sentiment": "neutral",
    },
    {
        "title": "比亚迪发布新车型",
        "summary": "同源重复标题用于验证去重逻辑。",
        "source": "Mock News",
        "published_at": "2026-05-09T09:30:00+08:00",
        "url": "https://example.com/news/byd-duplicate",
        "keywords": ["比亚迪", "002594.SZ"],
        "sentiment": "neutral",
    },
    {
        "title": "新能源行业政策风险引发关注",
        "summary": "公开报道提到补贴退坡和行业政策变化可能影响企业需求节奏。",
        "source": "Mock News",
        "published_at": "2026-05-08T08:30:00+08:00",
        "url": "https://example.com/news/byd-policy-risk",
        "keywords": ["比亚迪", "002594.SZ", "行业政策"],
        "sentiment": "neutral",
    },
    {
        "title": "贵州茅台披露渠道动向",
        "summary": "市场关注白酒渠道库存与价格表现。",
        "source": "Mock News",
        "published_at": "2026-05-09T09:00:00+08:00",
        "url": "https://example.com/news/maotai-1",
        "keywords": ["贵州茅台", "600519.SH", "白酒"],
        "sentiment": "neutral",
    },
    {
        "title": "NVIDIA expands AI chip supply",
        "summary": "NVIDIA is reported to expand AI accelerator supply for cloud customers.",
        "source": "Mock News",
        "published_at": "2026-05-08T14:00:00-04:00",
        "url": "https://example.com/news/nvda-1",
        "keywords": ["英伟达", "NVDA", "NVIDIA", "AI chips"],
        "sentiment": "neutral",
    },
    {
        "title": "腾讯控股发布产品更新",
        "summary": "腾讯控股更新多项互联网服务，市场关注广告与游戏业务。",
        "source": "Mock News",
        "published_at": "2026-05-09T11:00:00+08:00",
        "url": "https://example.com/news/tencent-1",
        "keywords": ["腾讯控股", "腾讯", "0700.HK"],
        "sentiment": "neutral",
    },
    {
        "title": "旧新闻不应进入默认窗口",
        "summary": "这条 mock 新闻超过默认 7 天窗口。",
        "source": "Mock News",
        "published_at": "2026-04-20T09:00:00+08:00",
        "url": "https://example.com/news/old",
        "keywords": ["比亚迪", "002594.SZ"],
        "sentiment": "neutral",
    },
)


class MockNewsProvider(NewsProvider):
    """Deterministic in-memory news provider for MVP development."""

    def search_news(self, *, stock: StockSchema) -> Sequence[Mapping[str, Any]]:
        search_terms = {stock.symbol.casefold(), stock.name.casefold()}
        results: list[dict[str, Any]] = []

        for item in MOCK_NEWS:
            keywords = [str(keyword).casefold() for keyword in item.get("keywords", [])]
            text_fields = [
                str(item.get("title", "")).casefold(),
                str(item.get("summary", "")).casefold(),
                *keywords,
            ]
            if any(term in field for term in search_terms for field in text_fields):
                results.append(item.copy())

        return results
