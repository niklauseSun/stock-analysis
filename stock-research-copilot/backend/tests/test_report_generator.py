from datetime import datetime

import pytest

from app.core.errors import AppError
from app.schemas.announcement import AnnouncementSchema
from app.schemas.market_data import MarketDataSchema
from app.schemas.news import NewsItemSchema
from app.schemas.stock import StockSchema
from app.services.compliance_service import COMPLIANCE_DISCLAIMER
from app.services.prompt_builder import REQUIRED_REPORT_SECTIONS
from app.services.report_generator import ReportGenerator


class FakeLLMService:
    def __init__(self, response: str) -> None:
        self.response = response
        self.prompt: str | None = None
        self.prompt_version: str | None = None

    def generate_text(self, prompt: str, *, prompt_version: str, report_id=None) -> str:
        self.prompt = prompt
        self.prompt_version = prompt_version
        return self.response


def _sample_inputs() -> tuple[
    StockSchema,
    MarketDataSchema,
    list[NewsItemSchema],
    list[AnnouncementSchema],
]:
    stock = StockSchema(
        symbol="002594.SZ",
        name="比亚迪",
        market="CN",
        exchange="SZSE",
        currency="CNY",
    )
    market_data = MarketDataSchema(
        symbol="002594.SZ",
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
    news = [
        NewsItemSchema(
            title="比亚迪发布新车型",
            summary="公司发布新车型，市场关注度提升。",
            source="Mock News",
            published_at=datetime.fromisoformat("2026-05-09T10:30:00+08:00"),
            url="https://example.com/news/1",
            keywords=["比亚迪", "新能源车"],
            sentiment="neutral",
        )
    ]
    announcements = [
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
    return stock, market_data, news, announcements


def _compliant_markdown() -> str:
    sections = "\n\n".join(
        f"## {section}\n基于输入数据整理，未提供任何交易动作建议。"
        for section in REQUIRED_REPORT_SECTIONS
    )
    return f"{sections}\n\n{COMPLIANCE_DISCLAIMER}"


def test_report_generator_returns_validated_markdown_and_uses_prompt_version() -> None:
    llm_service = FakeLLMService(response=_compliant_markdown())
    generator = ReportGenerator(llm_service=llm_service)
    stock, market_data, news, announcements = _sample_inputs()

    report = generator.generate_report(
        stock=stock,
        market_data=market_data,
        news=news,
        announcements=announcements,
    )

    assert report == _compliant_markdown()
    assert llm_service.prompt is not None
    assert '"symbol":"002594.SZ"' in llm_service.prompt
    assert llm_service.prompt_version == "stock_report_v1"


def test_report_generator_rewrites_forbidden_output() -> None:
    llm_service = FakeLLMService(
        response=f"{_compliant_markdown()}\n\n建议买入，目标价 300 元。"
    )
    generator = ReportGenerator(llm_service=llm_service)
    stock, market_data, news, announcements = _sample_inputs()

    report = generator.generate_report(
        stock=stock,
        market_data=market_data,
        news=news,
        announcements=announcements,
    )

    assert "建议买入" not in report
    assert "目标价" not in report
    assert report.endswith(COMPLIANCE_DISCLAIMER)
    assert generator.last_compliance_result is not None
    assert generator.last_compliance_result.risk_level == "high"
    assert generator.last_compliance_result.passed is False


def test_report_generator_rejects_missing_required_sections() -> None:
    llm_service = FakeLLMService(response=f"## 核心摘要\n内容\n\n{COMPLIANCE_DISCLAIMER}")
    generator = ReportGenerator(llm_service=llm_service)
    stock, market_data, news, announcements = _sample_inputs()

    with pytest.raises(AppError) as exc_info:
        generator.generate_report(
            stock=stock,
            market_data=market_data,
            news=news,
            announcements=announcements,
        )

    assert exc_info.value.code == "REPORT_FORMAT_INVALID"


def test_report_generator_requires_insufficient_data_note_when_sources_are_missing() -> None:
    llm_service = FakeLLMService(response=_compliant_markdown())
    generator = ReportGenerator(llm_service=llm_service)
    stock, market_data, _news, _announcements = _sample_inputs()

    with pytest.raises(AppError) as exc_info:
        generator.generate_report(
            stock=stock,
            market_data=market_data,
            news=[],
            announcements=[],
        )

    assert exc_info.value.code == "REPORT_FORMAT_INVALID"
    assert "数据不足" in str(exc_info.value.details)
