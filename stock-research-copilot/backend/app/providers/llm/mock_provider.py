from uuid import uuid4

from app.prompts.daily_report_v1 import (
    REQUIRED_DAILY_REPORT_SECTIONS,
)
from app.prompts.stock_report_v1 import MANDATORY_DISCLAIMER, REQUIRED_REPORT_SECTIONS
from app.prompts.stock_research_graph_v1 import REQUIRED_STOCK_RESEARCH_GRAPH_SECTIONS
from app.providers.llm.base import LLMProvider, LLMResponse, LLMUsage


class MockLLMProvider(LLMProvider):
    """Deterministic local LLM provider used when no API key is configured."""

    def __init__(self, *, model_name: str = "mock-llm") -> None:
        self._model_name = model_name

    @property
    def model_name(self) -> str:
        return self._model_name

    def generate_text(self, prompt: str) -> LLMResponse:
        prompt_tokens = self._estimate_tokens(prompt)
        text = self._build_mock_report(prompt)
        completion_tokens = self._estimate_tokens(text)

        return LLMResponse(
            text=text,
            model_name=self.model_name,
            request_id=f"mock_{uuid4().hex}",
            usage=LLMUsage(
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=prompt_tokens + completion_tokens,
            ),
        )

    def _estimate_tokens(self, value: str) -> int:
        stripped_value = value.strip()
        if not stripped_value:
            return 0
        return max(1, len(stripped_value) // 4)

    def _build_mock_report(self, prompt: str) -> str:
        if "StockResearchGraph 输入数据 JSON" in prompt:
            return self._build_mock_stock_research_graph_report()

        if "日报输入数据 JSON" in prompt:
            return self._build_mock_daily_report(prompt)

        if "输入数据 JSON" not in prompt:
            return (
                "Mock LLM response. This placeholder is for local development only "
                "and must not be treated as investment advice."
            )

        sections = []
        for section in REQUIRED_REPORT_SECTIONS:
            body = "Mock LLM response. 基于输入数据整理，未提供任何交易动作建议。"
            if section in {"新闻面分析", "公告面分析"} and "数据不足" in prompt:
                body += " 若对应输入为空，则该部分数据不足，需要继续补充公开资料。"
            sections.append(f"## {section}\n{body}")

        return "\n\n".join(sections) + f"\n\n{MANDATORY_DISCLAIMER}"

    def _build_mock_stock_research_graph_report(self) -> str:
        sections = []
        for section in REQUIRED_STOCK_RESEARCH_GRAPH_SECTIONS:
            body = "Mock LLM response. 基于图节点输入数据整理，未提供任何交易动作建议。"
            if section == "风险事件与不确定性":
                body += " 节点失败或数据为空时，仅说明数据不足，不补充未核验内容。"
            sections.append(f"## {section}\n{body}")

        return "\n\n".join(sections) + f"\n\n{MANDATORY_DISCLAIMER}"

    def _build_mock_daily_report(self, prompt: str) -> str:
        sections = []
        for section in REQUIRED_DAILY_REPORT_SECTIONS:
            body = "Mock LLM response. 基于自选股输入数据整理，未提供任何交易动作建议。"
            if section == "今日市场概览":
                body += " 该概览仅反映自选股样本，不代表全市场。"
            if section in {"异动股票", "最新新闻", "重要公告", "风险事件"} and "数据不足" in prompt:
                body += " 若对应输入为空，则该部分数据不足，需要继续补充公开资料。"
            sections.append(f"## {section}\n{body}")

        return "\n\n".join(sections) + f"\n\n{MANDATORY_DISCLAIMER}"
