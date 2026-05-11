from dataclasses import dataclass
from typing import Protocol

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.logger import get_logger
from app.models import RiskEvent, WatchlistItem
from app.repositories.risk_events import RiskEventRepository
from app.repositories.watchlist import WatchlistRepository
from app.schemas.announcement import AnnouncementSchema
from app.schemas.news import NewsItemSchema
from app.schemas.risk_event import (
    DetectedRiskEvent,
    RiskEventResponse,
    RiskEventType,
    RiskLevel,
    RiskSourceType,
)
from app.services.stock_resolver import StockResolver
from app.services.watchlist_service import MOCK_USER_ID

logger = get_logger(__name__)


class NewsClient(Protocol):
    def list_news(self, symbol: str) -> list[NewsItemSchema]:
        """Return validated news metadata for a normalized symbol."""


class AnnouncementClient(Protocol):
    def list_announcements(self, symbol: str) -> list[AnnouncementSchema]:
        """Return validated announcement metadata for a normalized symbol."""


@dataclass(frozen=True)
class RiskRule:
    """Maintainable keyword rule for a conservative risk signal."""

    event_type: RiskEventType
    risk_level: RiskLevel
    keywords: tuple[str, ...]
    source_types: tuple[RiskSourceType, ...] = ("news", "announcement")


RISK_RULES: tuple[RiskRule, ...] = (
    RiskRule(
        "大股东减持",
        "medium",
        ("大股东减持", "股东减持", "减持计划", "拟减持", "集中竞价减持"),
    ),
    RiskRule(
        "业绩下滑",
        "medium",
        ("业绩下滑", "业绩下降", "利润下滑", "净利润下降", "营收下滑", "收入下降"),
    ),
    RiskRule("亏损扩大", "high", ("亏损扩大", "亏损增加", "净亏损扩大")),
    RiskRule("商誉减值", "high", ("商誉减值", "计提商誉", "商誉计提")),
    RiskRule("监管处罚", "high", ("监管处罚", "行政处罚", "处罚决定", "被处罚")),
    RiskRule("问询函", "medium", ("问询函", "监管问询", "关注函")),
    RiskRule("诉讼仲裁", "high", ("诉讼", "仲裁", "重大诉讼")),
    RiskRule("债务风险", "high", ("债务逾期", "债务风险", "流动性风险", "违约", "偿债压力")),
    RiskRule("高管变动", "low", ("高管变动", "董事辞职", "总经理辞职", "董事长辞职", "管理层变动")),
    RiskRule("股权质押", "medium", ("股权质押", "股份质押", "质押比例")),
    RiskRule("解禁", "medium", ("限售股解禁", "解禁", "股份上市流通")),
    RiskRule("重大重组失败", "high", ("重组失败", "终止重大资产重组", "重大重组终止")),
    RiskRule(
        "行业政策风险",
        "medium",
        ("行业政策风险", "政策收紧", "监管政策", "补贴退坡", "行业政策"),
    ),
)

RISK_LEVEL_ORDER: dict[RiskLevel, int] = {"high": 0, "medium": 1, "low": 2}


class RiskEventRuleEngine:
    """Rule engine that matches conservative risk signals in source metadata."""

    def __init__(self, *, rules: tuple[RiskRule, ...] = RISK_RULES) -> None:
        self.rules = rules

    def detect(
        self,
        *,
        stock_symbol: str,
        news: list[NewsItemSchema],
        announcements: list[AnnouncementSchema],
    ) -> list[DetectedRiskEvent]:
        events: list[DetectedRiskEvent] = []

        for item in news:
            events.extend(
                self._detect_in_source(
                    stock_symbol=stock_symbol,
                    source_type="news",
                    title=item.title,
                    summary=item.summary,
                    source=item.source,
                    source_url=str(item.url),
                    published_at=item.published_at,
                )
            )

        for item in announcements:
            events.extend(
                self._detect_in_source(
                    stock_symbol=stock_symbol,
                    source_type="announcement",
                    title=item.title,
                    summary=item.summary,
                    source=item.source,
                    source_url=str(item.url),
                    published_at=item.published_at,
                )
            )

        return self._dedupe(events)

    def _detect_in_source(
        self,
        *,
        stock_symbol: str,
        source_type: RiskSourceType,
        title: str,
        summary: str,
        source: str,
        source_url: str,
        published_at,
    ) -> list[DetectedRiskEvent]:
        source_text = f"{title}\n{summary}".casefold()
        events: list[DetectedRiskEvent] = []

        for rule in self.rules:
            if source_type not in rule.source_types:
                continue

            matched_keywords = [
                keyword
                for keyword in rule.keywords
                if keyword.casefold() in source_text
            ]
            if not matched_keywords:
                continue

            events.append(
                DetectedRiskEvent(
                    symbol=stock_symbol,
                    event_type=rule.event_type,
                    risk_level=rule.risk_level,
                    summary=self._build_summary(
                        event_type=rule.event_type,
                        matched_keywords=matched_keywords,
                    ),
                    source_type=source_type,
                    source=source,
                    source_title=title,
                    source_url=source_url,
                    published_at=published_at,
                    matched_keywords=matched_keywords,
                )
            )

        return events

    def _build_summary(
        self,
        *,
        event_type: RiskEventType,
        matched_keywords: list[str],
    ) -> str:
        keywords = "、".join(matched_keywords[:3])
        return (
            f"公开信息中出现“{keywords}”等与{event_type}相关的表述，"
            "仅作为风险线索；需结合原文、公司后续公告和经营背景继续核验。"
        )

    def _dedupe(self, events: list[DetectedRiskEvent]) -> list[DetectedRiskEvent]:
        seen: set[tuple[str, str, str, str]] = set()
        deduped: list[DetectedRiskEvent] = []

        for event in events:
            key = (
                event.symbol,
                event.event_type,
                event.source_type,
                str(event.source_url),
            )
            if key in seen:
                continue
            seen.add(key)
            deduped.append(event)

        return deduped


class RiskEventService:
    """Identify, persist, and return stock risk events from news and announcements."""

    def __init__(
        self,
        *,
        session: Session,
        stock_resolver: StockResolver,
        news_service: NewsClient,
        announcement_service: AnnouncementClient,
        rule_engine: RiskEventRuleEngine | None = None,
        repository: RiskEventRepository | None = None,
        watchlist_repository: WatchlistRepository | None = None,
    ) -> None:
        self.session = session
        self.stock_resolver = stock_resolver
        self.news_service = news_service
        self.announcement_service = announcement_service
        self.rule_engine = rule_engine or RiskEventRuleEngine()
        self.repository = repository or RiskEventRepository(session)
        self.watchlist_repository = watchlist_repository or WatchlistRepository(session)

    def list_stock_risk_events(self, symbol: str) -> list[RiskEventResponse]:
        stock = self.stock_resolver.resolve(symbol)
        persisted = self._detect_and_persist_symbol(stock.symbol)
        return [self._to_response(event) for event in self._sort_events(persisted)]

    def list_watchlist_risk_events(
        self,
        *,
        user_id: str = MOCK_USER_ID,
    ) -> list[RiskEventResponse]:
        items = self.watchlist_repository.list_by_user(user_id)
        persisted: list[RiskEvent] = []

        for item in items:
            persisted.extend(self._detect_and_persist_item(item))

        return [self._to_response(event) for event in self._sort_events(persisted)]

    def _detect_and_persist_item(self, item: WatchlistItem) -> list[RiskEvent]:
        try:
            stock = self.stock_resolver.resolve(item.symbol)
        except AppError:
            logger.warning(
                "Skipping unresolved watchlist symbol while detecting risks: %s",
                item.symbol,
            )
            return []

        return self._detect_and_persist_symbol(stock.symbol)

    def _detect_and_persist_symbol(self, symbol: str) -> list[RiskEvent]:
        news = self._safe_list_news(symbol)
        announcements = self._safe_list_announcements(symbol)
        detected_events = self.rule_engine.detect(
            stock_symbol=symbol,
            news=news,
            announcements=announcements,
        )
        persisted_events = [
            self.repository.create_or_get(
                symbol=event.symbol,
                event_type=event.event_type,
                risk_level=event.risk_level,
                summary=event.summary,
                source_type=event.source_type,
                source=event.source,
                source_title=event.source_title,
                source_url=str(event.source_url),
                published_at=event.published_at,
                matched_keywords=event.matched_keywords,
            )
            for event in detected_events
        ]
        self.session.commit()
        for event in persisted_events:
            self.session.refresh(event)
        return persisted_events

    def _safe_list_news(self, symbol: str) -> list[NewsItemSchema]:
        try:
            return self.news_service.list_news(symbol)
        except AppError as exc:
            logger.warning("%s while detecting risks for %s: %s", exc.code, symbol, exc.message)
            return []

    def _safe_list_announcements(self, symbol: str) -> list[AnnouncementSchema]:
        try:
            return self.announcement_service.list_announcements(symbol)
        except AppError as exc:
            logger.warning("%s while detecting risks for %s: %s", exc.code, symbol, exc.message)
            return []

    def _sort_events(self, events: list[RiskEvent]) -> list[RiskEvent]:
        return sorted(
            events,
            key=lambda event: (
                RISK_LEVEL_ORDER.get(event.risk_level, 99),
                -event.published_at.timestamp(),
            ),
        )

    def _to_response(self, event: RiskEvent) -> RiskEventResponse:
        return RiskEventResponse(
            id=event.id,
            symbol=event.symbol,
            event_type=event.event_type,
            risk_level=event.risk_level,
            summary=event.summary,
            source_type=event.source_type,
            source=event.source,
            source_title=event.source_title,
            source_url=event.source_url,
            published_at=event.published_at,
            matched_keywords=event.matched_keywords,
            created_at=event.created_at,
        )
