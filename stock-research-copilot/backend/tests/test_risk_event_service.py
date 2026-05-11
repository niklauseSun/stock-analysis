from datetime import datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models import Base
from app.schemas.announcement import AnnouncementSchema
from app.schemas.news import NewsItemSchema
from app.services.risk_event_service import RiskEventRuleEngine, RiskEventService
from app.services.stock_resolver import StockResolver


class FakeNewsService:
    def list_news(self, symbol: str) -> list[NewsItemSchema]:
        return [
            NewsItemSchema(
                title="比亚迪面临行业政策风险讨论",
                summary="公开报道提到新能源补贴退坡可能影响行业需求。",
                source="Mock News",
                published_at=datetime.fromisoformat("2026-05-08T09:00:00+08:00"),
                url="https://example.com/news/policy-risk",
                keywords=["比亚迪", symbol],
                sentiment="neutral",
            )
        ]


class FakeAnnouncementService:
    def list_announcements(self, symbol: str) -> list[AnnouncementSchema]:
        return [
            AnnouncementSchema(
                title="关于收到监管问询函的公告",
                summary="公司收到交易所问询函，后续将按要求回复。",
                type="监管",
                is_important=True,
                published_at=datetime.fromisoformat("2026-04-22T18:00:00+08:00"),
                url="https://example.com/announcement/inquiry",
                source="Mock Announcement",
            ),
            AnnouncementSchema(
                title="股东减持股份计划公告",
                summary="持股 5% 以上股东披露拟减持计划。",
                type="减持",
                is_important=True,
                published_at=datetime.fromisoformat("2026-04-18T18:00:00+08:00"),
                url="https://example.com/announcement/reduce",
                source="Mock Announcement",
            ),
        ]


def test_rule_engine_detects_conservative_risk_events_from_news_and_announcements() -> None:
    engine = RiskEventRuleEngine()

    events = engine.detect(
        stock_symbol="002594.SZ",
        news=FakeNewsService().list_news("002594.SZ"),
        announcements=FakeAnnouncementService().list_announcements("002594.SZ"),
    )

    assert {event.event_type for event in events} == {
        "行业政策风险",
        "问询函",
        "大股东减持",
    }
    assert all(event.source for event in events)
    assert all(event.published_at for event in events)
    assert all("风险线索" in event.summary for event in events)
    assert "确定" not in " ".join(event.summary for event in events)


def test_risk_event_service_persists_events_without_duplicate_rows() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)

    with session_factory() as session:
        service = RiskEventService(
            session=session,
            stock_resolver=StockResolver(),
            news_service=FakeNewsService(),
            announcement_service=FakeAnnouncementService(),
        )

        first = service.list_stock_risk_events("002594")
        second = service.list_stock_risk_events("002594.SZ")

        assert len(first) == 3
        assert len(second) == 3
        assert {event.event_type for event in second} == {
            "行业政策风险",
            "问询函",
            "大股东减持",
        }
