from collections.abc import Generator

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.errors import AppError
from app.db.session import get_db
from app.main import app
from app.models import Base, LLMCallLog, StockReport
from app.providers.announcements.mock import MockAnnouncementProvider
from app.providers.financial_data.mock import MockFinancialDataProvider
from app.providers.llm.mock_provider import MockLLMProvider
from app.providers.market_data.mock import MockMarketDataProvider
from app.providers.peer_stocks.mock import MockPeerStockProvider
from app.services.announcement_service import AnnouncementService
from app.services.compliance_service import COMPLIANCE_DISCLAIMER
from app.services.industry_compare_service import IndustryCompareService
from app.services.llm_service import LLMService
from app.services.market_data_service import MarketDataService
from app.services.risk_event_service import RiskEventService
from app.services.stock_research_graph import StockResearchGraph
from app.services.stock_resolver import StockResolver


class FailingNewsService:
    def list_news(self, _symbol: str):
        raise AppError(
            code="NEWS_PROVIDER_ERROR",
            message="News provider failed",
            status_code=502,
            details=None,
        )


def _client_with_memory_db() -> tuple[TestClient, sessionmaker[Session]]:
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)

    def override_get_db() -> Generator[Session, None, None]:
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app), session_factory


def test_stock_research_agent_summary_graph_returns_intermediate_steps() -> None:
    client, session_factory = _client_with_memory_db()

    try:
        response = client.post(
            "/api/agents/stock-research",
            json={"query": "比亚迪", "market": "CN", "report_type": "summary"},
        )

        assert response.status_code == 200
        payload = response.json()
        step_names = [step["node"] for step in payload["intermediate_steps"]]

        assert payload["report_id"]
        assert payload["intent"] == "summary"
        assert payload["stock"]["symbol"] == "002594.SZ"
        assert payload["market_data"]["symbol"] == "002594.SZ"
        assert isinstance(payload["news"], list)
        assert isinstance(payload["announcements"], list)
        assert isinstance(payload["risk_events"], list)
        assert payload["ai_report"]["format"] == "markdown"
        assert payload["ai_report"]["content"].endswith(COMPLIANCE_DISCLAIMER)
        assert payload["compliance_result"]["risk_level"] == "low"
        assert payload["errors"] == []
        assert step_names[-1] == "compliance_node"
        assert "intent_node" in step_names
        assert "market_node" in step_names
        assert "news_node" in step_names
        assert "announcement_node" in step_names
        assert "risk_node" in step_names
        assert "report_node" in step_names

        with session_factory() as session:
            reports = session.scalars(select(StockReport)).all()
            llm_logs = session.scalars(select(LLMCallLog)).all()

        assert len(reports) == 1
        assert reports[0].report_type == "summary"
        assert reports[0].ai_report["format"] == "markdown"
        assert len(llm_logs) == 1
        assert llm_logs[0].status == "SUCCESS"
    finally:
        app.dependency_overrides.clear()


def test_stock_research_agent_financial_branch_skips_news_nodes() -> None:
    client, _session_factory = _client_with_memory_db()

    try:
        response = client.post(
            "/api/agents/stock-research",
            json={"query": "比亚迪", "market": "CN", "report_type": "financial"},
        )

        assert response.status_code == 200
        payload = response.json()
        step_names = [step["node"] for step in payload["intermediate_steps"]]

        assert payload["intent"] == "financial"
        assert payload["stock"]["symbol"] == "002594.SZ"
        assert payload["financial_data"]["revenue"] is not None
        assert payload["financial_ratios"]["data_quality_notes"] == []
        assert payload["news"] == []
        assert payload["announcements"] == []
        assert "financial_node" in step_names
        assert "news_node" not in step_names
        assert "announcement_node" not in step_names
        assert step_names[-1] == "compliance_node"
        assert payload["ai_report"]["content"].endswith(COMPLIANCE_DISCLAIMER)
    finally:
        app.dependency_overrides.clear()


def test_stock_research_graph_degrades_when_news_node_fails() -> None:
    _client, session_factory = _client_with_memory_db()
    stock_resolver = StockResolver()

    try:
        with session_factory() as session:
            news_service = FailingNewsService()
            announcement_service = AnnouncementService(
                provider=MockAnnouncementProvider(),
                redis_client=None,
                stock_resolver=stock_resolver,
            )
            graph = StockResearchGraph(
                session=session,
                stock_resolver=stock_resolver,
                market_data_service=MarketDataService(
                    provider=MockMarketDataProvider(),
                    redis_client=None,
                    stock_resolver=stock_resolver,
                ),
                news_service=news_service,
                announcement_service=announcement_service,
                financial_data_provider=MockFinancialDataProvider(),
                industry_compare_service=IndustryCompareService(
                    stock_resolver=stock_resolver,
                    peer_stock_provider=MockPeerStockProvider(),
                ),
                risk_event_service=RiskEventService(
                    session=session,
                    stock_resolver=stock_resolver,
                    news_service=news_service,
                    announcement_service=announcement_service,
                ),
                llm_service=LLMService(provider=MockLLMProvider(), session=session),
            )

            response = graph.run(query="比亚迪", market="CN", report_type="summary")

        step_by_node = {step.node: step for step in response.intermediate_steps}

        assert response.news == []
        assert step_by_node["news_node"].status == "degraded"
        assert response.errors[0].node == "news_node"
        assert response.errors[0].code == "NEWS_PROVIDER_ERROR"
        assert response.ai_report.content.endswith(COMPLIANCE_DISCLAIMER)
        assert response.intermediate_steps[-1].node == "compliance_node"
    finally:
        app.dependency_overrides.clear()
