from sqlalchemy import create_engine
from sqlalchemy.dialects import postgresql, sqlite
from sqlalchemy.orm import sessionmaker

from app.models import (
    Base,
    DailyReport,
    LLMCallLog,
    QueryLog,
    RiskEvent,
    Stock,
    StockReport,
    WatchlistItem,
)
from app.models.types import json_document_type
from app.repositories.daily_reports import DailyReportRepository
from app.repositories.llm_call_logs import LLMCallLogRepository
from app.repositories.query_logs import QueryLogRepository
from app.repositories.reports import ReportRepository
from app.repositories.stock_reports import StockReportRepository
from app.repositories.stocks import StockRepository
from app.repositories.watchlist import WatchlistRepository


def test_required_tables_are_registered() -> None:
    assert {
        "stocks",
        "stock_reports",
        "query_logs",
        "llm_call_logs",
        "watchlist_items",
        "daily_reports",
        "risk_events",
    }.issubset(Base.metadata.tables.keys())


def test_json_document_type_uses_jsonb_on_postgresql_and_json_on_sqlite() -> None:
    json_type = json_document_type()

    assert json_type.dialect_impl(postgresql.dialect()).__class__.__name__ == "_PGJSONB"
    assert json_type.dialect_impl(sqlite.dialect()).__class__.__name__ == "_SQliteJson"


def test_repositories_can_create_and_read_records() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)

    with session_factory() as session:
        stocks = StockRepository(session)
        reports = StockReportRepository(session)
        report_reader = ReportRepository(session)
        queries = QueryLogRepository(session)
        llm_calls = LLMCallLogRepository(session)
        watchlist = WatchlistRepository(session)
        daily_reports = DailyReportRepository(session)
        from app.repositories.risk_events import RiskEventRepository

        risk_events = RiskEventRepository(session)

        stock = stocks.create(
            symbol="AAPL",
            name="Apple Inc.",
            market="US",
            exchange="NASDAQ",
            industry="Consumer Electronics",
            currency="USD",
        )
        session.commit()

        assert stocks.get_by_symbol("AAPL", market="US", exchange="NASDAQ") == stock

        report = reports.create(
            symbol="AAPL",
            report_type="MVP_RESEARCH",
            input_query="Apple",
            market_data={"price": 100},
            news=[{"title": "News"}],
            announcements=[],
            ai_report={"summary": "Neutral research summary"},
            compliance_result={"status": "PASS"},
            model_name="mock-model",
            prompt_version="research_report_v1",
        )
        query_log = queries.create(
            query="Apple",
            symbol="AAPL",
            status="SUCCESS",
            latency_ms=120,
        )
        llm_log = llm_calls.create(
            request_id="req_123",
            report_id=report.id,
            model_name="mock-model",
            prompt_version="research_report_v1",
            prompt_tokens=10,
            completion_tokens=20,
            total_tokens=30,
            latency_ms=200,
            status="SUCCESS",
        )
        watchlist_item = watchlist.create(
            user_id="mock-user",
            symbol="AAPL",
            group_name="Tech",
            note="Track earnings",
        )
        daily_report = daily_reports.create(
            user_id="mock-user",
            report_date="2026-05-09",
            content={"content": "Daily report", "format": "markdown"},
            model_name="mock-model",
        )
        risk_event = risk_events.create_or_get(
            symbol="AAPL",
            event_type="监管处罚",
            risk_level="high",
            summary="公开信息中出现监管处罚相关表述，仅作为风险线索。",
            source_type="news",
            source="Mock News",
            source_title="Apple receives regulatory penalty",
            source_url="https://example.com/risk/apple-regulatory",
            published_at="2026-05-09T10:00:00+08:00",
            matched_keywords=["监管处罚"],
        )
        session.commit()

        assert reports.get(report.id) == report
        assert report_reader.get_by_id(report.id) == report
        assert queries.get(query_log.id) == query_log
        assert llm_calls.get(llm_log.id) == llm_log
        assert watchlist.get_by_user_symbol(user_id="mock-user", symbol="AAPL") == watchlist_item
        assert watchlist.list_by_user("mock-user") == [watchlist_item]
        assert watchlist.delete_by_user_symbol(user_id="mock-user", symbol="AAPL") is True
        assert watchlist.delete_by_user_symbol(user_id="mock-user", symbol="AAPL") is False
        assert (
            daily_reports.get_by_user_date(user_id="mock-user", report_date="2026-05-09")
            == daily_report
        )
        assert daily_reports.get_latest_by_user("mock-user") == daily_report
        assert risk_events.list_by_symbol("AAPL") == [risk_event]
        assert reports.list_by_symbol("AAPL") == [report]
        assert isinstance(report, StockReport)
        assert isinstance(daily_report, DailyReport)
        assert isinstance(risk_event, RiskEvent)
        assert isinstance(query_log, QueryLog)
        assert isinstance(llm_log, LLMCallLog)
        assert isinstance(stock, Stock)
        assert isinstance(watchlist_item, WatchlistItem)
