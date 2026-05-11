from datetime import datetime

import pytest
from fastapi import status
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.errors import AppError
from app.models import Base, QueryLog, StockReport
from app.repositories.user_profiles import UserProfileRepository
from app.schemas.announcement import AnnouncementSchema
from app.schemas.market_data import MarketDataSchema
from app.schemas.user_profile import UserProfileUpdateRequest
from app.services.compliance_service import COMPLIANCE_DISCLAIMER
from app.services.prompt_builder import REQUIRED_REPORT_SECTIONS
from app.services.stock_analysis_service import StockAnalysisService
from app.services.stock_resolver import StockResolver
from app.services.user_profile_service import UserProfileService


class StaticMarketDataService:
    def get_market_data(self, symbol: str) -> MarketDataSchema:
        return MarketDataSchema(
            symbol=symbol,
            price=238.5,
            change=3.2,
            change_percent=1.36,
            open=235.1,
            high=240.2,
            low=233.8,
            volume=12000000,
            turnover=2860000000,
            market_cap=690000000000,
            pe=24.5,
            pb=4.2,
            industry="汽车整车",
            source="Test Market Data",
            as_of=datetime.fromisoformat("2026-05-09T15:00:00+08:00"),
        )


class FailingNewsService:
    def list_news(self, symbol: str):
        raise AppError(
            code="NEWS_PROVIDER_ERROR",
            message="News provider failed",
            status_code=status.HTTP_502_BAD_GATEWAY,
            details={"symbol": symbol},
        )


class StaticAnnouncementService:
    def list_announcements(self, symbol: str) -> list[AnnouncementSchema]:
        return [
            AnnouncementSchema(
                title="2025年年度报告",
                type="财报",
                published_at=datetime.fromisoformat("2026-04-28T18:00:00+08:00"),
                url="https://example.com/announcement/1",
                summary="公司发布年度报告。",
                source="Mock Announcement",
                is_important=True,
            )
        ]


class StaticLLMService:
    @property
    def provider(self):
        class Provider:
            model_name = "static-llm"

        return Provider()

    def generate_text(self, prompt: str, *, prompt_version: str, report_id=None) -> str:
        sections = "\n\n".join(
            f"## {section}\n基于输入数据整理，未提供任何交易动作建议。"
            for section in REQUIRED_REPORT_SECTIONS
        )
        return f"{sections}\n\n新闻数据不足。\n\n{COMPLIANCE_DISCLAIMER}"


class CapturingLLMService(StaticLLMService):
    def __init__(self) -> None:
        self.prompts: list[str] = []

    def generate_text(self, prompt: str, *, prompt_version: str, report_id=None) -> str:
        self.prompts.append(prompt)
        return super().generate_text(prompt, prompt_version=prompt_version, report_id=report_id)


class FailingLLMService(StaticLLMService):
    def generate_text(self, prompt: str, *, prompt_version: str, report_id=None) -> str:
        raise AppError(
            code="LLM_PROVIDER_ERROR",
            message="LLM provider failed",
            status_code=status.HTTP_502_BAD_GATEWAY,
            details={"requestId": "llm_test"},
        )


@pytest.fixture
def db_session() -> Session:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)

    with session_factory() as session:
        yield session


def test_stock_analysis_service_allows_news_failure_and_persists_report(
    db_session: Session,
) -> None:
    service = StockAnalysisService(
        session=db_session,
        stock_resolver=StockResolver(),
        market_data_service=StaticMarketDataService(),
        news_service=FailingNewsService(),
        announcement_service=StaticAnnouncementService(),
        llm_service=StaticLLMService(),
    )

    response = service.analyze(query="比亚迪", market="CN", report_type="summary")

    assert response.stock.symbol == "002594.SZ"
    assert response.news == []
    assert len(response.announcements) == 1
    assert response.ai_report.content.endswith(COMPLIANCE_DISCLAIMER)
    assert response.compliance_result.risk_level == "low"

    reports = db_session.scalars(select(StockReport)).all()
    query_logs = db_session.scalars(select(QueryLog)).all()
    assert len(reports) == 1
    assert reports[0].symbol == "002594.SZ"
    assert reports[0].news == []
    assert reports[0].ai_report["format"] == "markdown"
    assert len(query_logs) == 1
    assert query_logs[0].status == "PARTIAL_SUCCESS"
    assert query_logs[0].error_message is not None
    assert "NEWS_PROVIDER_ERROR" in query_logs[0].error_message


def test_stock_analysis_service_logs_and_raises_llm_failure(db_session: Session) -> None:
    service = StockAnalysisService(
        session=db_session,
        stock_resolver=StockResolver(),
        market_data_service=StaticMarketDataService(),
        news_service=FailingNewsService(),
        announcement_service=StaticAnnouncementService(),
        llm_service=FailingLLMService(),
    )

    with pytest.raises(AppError) as exc_info:
        service.analyze(query="比亚迪", market="CN", report_type="summary")

    assert exc_info.value.code == "LLM_PROVIDER_ERROR"
    assert db_session.scalars(select(StockReport)).all() == []
    query_logs = db_session.scalars(select(QueryLog)).all()
    assert len(query_logs) == 1
    assert query_logs[0].status == "ERROR"
    assert query_logs[0].symbol == "002594.SZ"


def test_stock_analysis_service_includes_user_profile_in_prompt(db_session: Session) -> None:
    UserProfileService(repository=UserProfileRepository(db_session)).upsert_profile(
        request=UserProfileUpdateRequest(
            market_preference="CN",
            industries=["新能源车"],
            investment_style="growth",
            risk_profile="conservative",
            focus_factors=["financials", "valuation", "risk"],
        )
    )
    llm_service = CapturingLLMService()
    service = StockAnalysisService(
        session=db_session,
        stock_resolver=StockResolver(),
        market_data_service=StaticMarketDataService(),
        news_service=FailingNewsService(),
        announcement_service=StaticAnnouncementService(),
        llm_service=llm_service,
    )

    service.analyze(query="比亚迪", market="CN", report_type="summary")

    assert len(llm_service.prompts) == 1
    assert '"investment_style":"growth"' in llm_service.prompts[0]
    assert '"risk_profile":"conservative"' in llm_service.prompts[0]
    assert "更关注营收增速、利润增速、行业空间和增长可持续性" in llm_service.prompts[0]
    assert "更强调风险、回撤、数据不足和不确定性" in llm_service.prompts[0]
