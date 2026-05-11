import json
from collections.abc import Sequence
from typing import Any

from pydantic import BaseModel

from app.prompts.stock_report_v1 import (
    FORBIDDEN_REPORT_TERMS,
    MANDATORY_DISCLAIMER,
    REQUIRED_REPORT_SECTIONS,
    STOCK_REPORT_PROMPT_VERSION,
    render_stock_report_prompt,
)
from app.schemas.announcement import AnnouncementSchema
from app.schemas.market_data import MarketDataSchema
from app.schemas.news import NewsItemSchema
from app.schemas.stock import StockSchema
from app.schemas.user_profile import UserProfileResponse

__all__ = [
    "FORBIDDEN_REPORT_TERMS",
    "MANDATORY_DISCLAIMER",
    "REQUIRED_REPORT_SECTIONS",
    "STOCK_REPORT_PROMPT_VERSION",
    "PromptBuilder",
]


class PromptBuilder:
    """Build versioned prompts for stock research reports."""

    prompt_version = STOCK_REPORT_PROMPT_VERSION

    def build_stock_report_prompt(
        self,
        *,
        stock: StockSchema,
        market_data: MarketDataSchema,
        news: Sequence[NewsItemSchema],
        announcements: Sequence[AnnouncementSchema],
        user_profile: UserProfileResponse | None = None,
    ) -> str:
        """Build a constrained prompt for a structured Markdown report."""

        data_quality_notes = self._data_quality_notes(news=news, announcements=announcements)
        source_payload = {
            "stock": self._model_to_jsonable(stock),
            "market_data": self._model_to_jsonable(market_data),
            "news": [self._model_to_jsonable(item) for item in news],
            "announcements": [self._model_to_jsonable(item) for item in announcements],
            "data_quality_notes": data_quality_notes,
            "user_profile": self._model_to_jsonable(user_profile) if user_profile else None,
        }

        source_json = json.dumps(
            source_payload,
            ensure_ascii=False,
            separators=(",", ":"),
            sort_keys=True,
        )
        required_headings = "\n".join(f"## {section}" for section in REQUIRED_REPORT_SECTIONS)
        forbidden_terms = "、".join(f"“{term}”" for term in FORBIDDEN_REPORT_TERMS)
        data_quality_text = "\n".join(f"- {note}" for note in data_quality_notes)

        return render_stock_report_prompt(
            required_headings=required_headings,
            forbidden_terms=forbidden_terms,
            data_quality_text=data_quality_text,
            user_profile_text=self._user_profile_text(user_profile),
            source_json=source_json,
        )

    def _user_profile_text(self, user_profile: UserProfileResponse | None) -> str:
        if user_profile is None:
            return (
                "- 未提供用户画像：使用通用研究报告结构。\n"
                "- 即使存在用户画像，也不得因为用户画像输出买卖建议、仓位建议或收益承诺。"
            )

        industries = ", ".join(user_profile.industries) if user_profile.industries else "未限定"
        emphasis = [
            "- 根据用户画像调整报告侧重点，但不得因为用户画像输出买卖建议、仓位建议或收益承诺。",
            f"- market_preference：{user_profile.market_preference}。",
            f"- industries：{industries}。",
            f"- investment_style：{user_profile.investment_style}。",
            f"- risk_profile：{user_profile.risk_profile}。",
            f"- focus_factors：{', '.join(user_profile.focus_factors)}。",
            "- conservative：更强调风险、回撤、数据不足和不确定性。",
            "- growth：更关注营收增速、利润增速、行业空间和增长可持续性。",
            "- value：更关注估值、现金流、安全边际和资产质量。",
        ]

        if user_profile.risk_profile == "aggressive":
            emphasis.append("- aggressive：可以补充成长机会和行业弹性，但必须同步提示波动风险。")
        elif user_profile.risk_profile == "balanced":
            emphasis.append("- balanced：平衡呈现机会、风险和数据限制。")

        if user_profile.investment_style == "dividend":
            emphasis.append("- dividend：更关注分红稳定性、现金流覆盖和利润质量。")
        elif user_profile.investment_style == "short_term":
            emphasis.append("- short_term：可关注近期新闻、公告和波动，但不得预测短期涨跌。")
        elif user_profile.investment_style == "long_term":
            emphasis.append("- long_term：更关注长期竞争力、财务质量和行业周期。")

        focus_descriptions = {
            "financials": "财务指标、盈利质量和现金流",
            "news": "新闻变化和来源可信度",
            "valuation": "估值水平和可比口径",
            "technical": "行情表现和量价变化，不生成交易信号",
            "policy": "政策和监管环境",
            "risk": "风险事件、数据不足和不确定性",
        }
        focus_text = "；".join(
            focus_descriptions[factor] for factor in user_profile.focus_factors
        )
        emphasis.append(f"- 关注因素说明：{focus_text}。")

        return "\n".join(emphasis)

    def _data_quality_notes(
        self,
        *,
        news: Sequence[NewsItemSchema],
        announcements: Sequence[AnnouncementSchema],
    ) -> list[str]:
        notes = ["行情数据为输入快照，可能存在延迟。"]

        if not news:
            notes.append("新闻数据不足：输入中没有可用新闻。")
        if not announcements:
            notes.append("公告数据不足：输入中没有可用公告。")

        return notes

    def _model_to_jsonable(self, model: BaseModel) -> dict[str, Any]:
        return model.model_dump(mode="json")
