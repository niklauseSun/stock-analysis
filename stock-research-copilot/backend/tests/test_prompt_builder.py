from datetime import datetime

from app.schemas.announcement import AnnouncementSchema
from app.schemas.market_data import MarketDataSchema
from app.schemas.news import NewsItemSchema
from app.schemas.stock import StockSchema
from app.schemas.user_profile import UserProfileResponse
from app.services.prompt_builder import (
    MANDATORY_DISCLAIMER,
    REQUIRED_REPORT_SECTIONS,
    STOCK_REPORT_PROMPT_VERSION,
    PromptBuilder,
)


def test_prompt_builder_includes_constraints_sections_and_source_data() -> None:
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

    builder = PromptBuilder()
    prompt = builder.build_stock_report_prompt(
        stock=stock,
        market_data=market_data,
        news=news,
        announcements=announcements,
    )

    assert builder.prompt_version == STOCK_REPORT_PROMPT_VERSION
    assert "不得给出明确买入、卖出、持有建议" in prompt
    assert "不得承诺收益" in prompt
    assert "不得预测短期股价一定上涨或下跌" in prompt
    assert "稳赚" in prompt
    assert "目标价" in prompt
    assert "内部消息" in prompt
    assert "不要编造任何输入中不存在的数据" in prompt
    assert MANDATORY_DISCLAIMER in prompt
    for section in REQUIRED_REPORT_SECTIONS:
        assert f"## {section}" in prompt

    assert '"symbol":"002594.SZ"' in prompt
    assert '"name":"比亚迪"' in prompt
    assert '"price":238.5' in prompt
    assert '"title":"比亚迪发布新车型"' in prompt
    assert '"source":"Mock News"' in prompt
    assert '"title":"2025年年度报告"' in prompt
    assert '"is_important":true' in prompt


def test_prompt_builder_marks_missing_news_and_announcements_as_insufficient() -> None:
    stock = StockSchema(
        symbol="NVDA",
        name="英伟达",
        market="US",
        exchange="NASDAQ",
        currency="USD",
    )
    market_data = MarketDataSchema(
        symbol="NVDA",
        price=900.0,
        change=0.0,
        change_percent=0.0,
        open=900.0,
        high=905.0,
        low=895.0,
        volume=1000000,
        turnover=900000000,
        market_cap=2200000000000,
        pe=70.0,
        pb=35.0,
        industry="Semiconductors",
        source="Test Market Data",
        as_of=datetime.fromisoformat("2026-05-09T16:00:00+00:00"),
    )

    prompt = PromptBuilder().build_stock_report_prompt(
        stock=stock,
        market_data=market_data,
        news=[],
        announcements=[],
    )

    assert "新闻数据不足" in prompt
    assert "公告数据不足" in prompt
    assert "数据不足时必须在相关章节明确说明" in prompt


def test_prompt_builder_includes_user_profile_research_preferences() -> None:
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
    profile = UserProfileResponse(
        user_id="mock-user",
        market_preference="CN",
        industries=["新能源车"],
        investment_style="growth",
        risk_profile="conservative",
        focus_factors=["financials", "valuation", "risk"],
    )

    prompt = PromptBuilder().build_stock_report_prompt(
        stock=stock,
        market_data=market_data,
        news=[],
        announcements=[],
        user_profile=profile,
    )

    assert "用户研究偏好" in prompt
    assert "conservative：更强调风险、回撤、数据不足和不确定性" in prompt
    assert "growth：更关注营收增速、利润增速、行业空间和增长可持续性" in prompt
    assert "value：更关注估值、现金流、安全边际和资产质量" in prompt
    assert '"risk_profile":"conservative"' in prompt
    assert '"investment_style":"growth"' in prompt
    assert "不得因为用户画像输出买卖建议" in prompt
