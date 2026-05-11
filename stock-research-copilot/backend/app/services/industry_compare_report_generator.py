from collections.abc import Iterable

from app.prompts.stock_report_v1 import MANDATORY_DISCLAIMER
from app.schemas.industry_comparison import IndustryComparisonItem
from app.schemas.stock import StockSchema

INDUSTRY_COMPARE_REPORT_VERSION = "industry_compare_v1"
INDUSTRY_COMPARE_MODEL_NAME = "rule-based-industry-compare-v1"


class IndustryCompareReportGenerator:
    """Generate a conservative Markdown summary for industry peer comparison."""

    required_sections: tuple[str, ...] = (
        "行业对比摘要",
        "规模相对位置",
        "盈利能力相对位置",
        "成长性相对位置",
        "估值相对位置",
        "风险提示",
    )

    def generate(
        self,
        *,
        stock: StockSchema,
        industry: str,
        comparison: list[IndustryComparisonItem],
    ) -> str:
        sections = {
            "行业对比摘要": self._summary(stock, industry, comparison),
            "规模相对位置": self._position_text(
                stock=stock,
                comparison=comparison,
                label="规模",
                fields=("market_cap", "revenue"),
                higher_text="相对靠前",
                lower_text="相对靠后",
            ),
            "盈利能力相对位置": self._position_text(
                stock=stock,
                comparison=comparison,
                label="盈利能力",
                fields=("gross_margin", "net_margin", "roe"),
                higher_text="相对靠前",
                lower_text="相对靠后",
            ),
            "成长性相对位置": self._position_text(
                stock=stock,
                comparison=comparison,
                label="成长性",
                fields=("revenue_yoy", "net_profit_yoy"),
                higher_text="相对靠前",
                lower_text="相对靠后",
            ),
            "估值相对位置": self._position_text(
                stock=stock,
                comparison=comparison,
                label="估值",
                fields=("pe", "pb"),
                higher_text="相对较高",
                lower_text="相对较低",
            ),
            "风险提示": self._risk_tip(comparison),
        }
        return "\n\n".join(
            f"## {section}\n{sections[section]}" for section in self.required_sections
        )

    def _summary(
        self,
        stock: StockSchema,
        industry: str,
        comparison: list[IndustryComparisonItem],
    ) -> str:
        peer_names = "、".join(item.stock.name for item in comparison if not item.is_target)
        data_gap_text = self._data_gap_text(comparison)
        return (
            f"{stock.name}（{stock.symbol}）所属行业为 {industry}。"
            f"本次 mock 同行业样本包含 {len(comparison)} 家公司"
            f"{f'，同行样本包括 {peer_names}' if peer_names else ''}。"
            "以下从规模、盈利能力、成长性、估值方面描述相对位置，"
            "仅用于研究框架整理，不形成股票优劣或交易动作判断。"
            f"{data_gap_text}"
        )

    def _position_text(
        self,
        *,
        stock: StockSchema,
        comparison: list[IndustryComparisonItem],
        label: str,
        fields: tuple[str, ...],
        higher_text: str,
        lower_text: str,
    ) -> str:
        scored_items = [
            (item, score)
            for item in comparison
            if (score := self._average_fields(item, fields)) is not None
        ]
        target_score = next(
            (
                score
                for item, score in scored_items
                if item.stock.symbol == stock.symbol
            ),
            None,
        )

        if target_score is None:
            return (
                f"{stock.name} 的{label}指标数据不足，当前无法形成可靠排序。"
                "表格中的 N/A 项未参与计算。"
            )

        ranked_items = sorted(scored_items, key=lambda item_score: item_score[1], reverse=True)
        rank = next(
            index + 1
            for index, (item, _score) in enumerate(ranked_items)
            if item.stock.symbol == stock.symbol
        )
        total = len(ranked_items)
        bucket = self._bucket(rank, total, higher_text=higher_text, lower_text=lower_text)
        metric_names = "、".join(self._metric_label(field) for field in fields)
        return (
            f"基于 {metric_names} 的可比字段，{stock.name} 在 {total} 个有数据样本中"
            f"位列第 {rank}，处于{bucket}。"
            "该排序仅反映当前 mock 数据截面，未考虑业务结构、会计口径和周期位置差异。"
        )

    def _risk_tip(self, comparison: list[IndustryComparisonItem]) -> str:
        notes = [
            "行业对比使用 mock 结构化数据，真实研究中需要核验数据源、统计口径和报告期一致性。",
            "PE、PB、利润增速和涨跌幅受市场环境、一次性因素和行业周期影响较大，不能单独作为判断依据。",
            "同行公司业务结构可能存在明显差异，横向比较只适合辅助理解相对位置。",
        ]
        if self._has_missing_values(comparison):
            notes.append("表格中的 N/A 表示指标缺失，相关维度的结论完整性受限。")
        notes.append(MANDATORY_DISCLAIMER)
        return "\n".join(f"- {note}" for note in notes)

    def _average_fields(self, item: IndustryComparisonItem, fields: Iterable[str]) -> float | None:
        values = [
            value
            for field in fields
            if (value := getattr(item.metrics, field)) is not None
        ]
        if not values:
            return None
        return sum(values) / len(values)

    def _bucket(
        self,
        rank: int,
        total: int,
        *,
        higher_text: str,
        lower_text: str,
    ) -> str:
        if total <= 2:
            return higher_text if rank == 1 else lower_text
        if rank <= max(1, total // 3):
            return higher_text
        if rank > total - max(1, total // 3):
            return lower_text
        return "中间区间"

    def _data_gap_text(self, comparison: list[IndustryComparisonItem]) -> str:
        if not self._has_missing_values(comparison):
            return ""
        return " 部分指标为 N/A，缺失项不会参与对应维度排序。"

    def _has_missing_values(self, comparison: list[IndustryComparisonItem]) -> bool:
        return any(
            value is None
            for item in comparison
            for value in item.metrics.model_dump().values()
        )

    def _metric_label(self, field: str) -> str:
        labels = {
            "market_cap": "市值",
            "revenue": "营收",
            "gross_margin": "毛利率",
            "net_margin": "净利率",
            "roe": "ROE",
            "revenue_yoy": "营收增速",
            "net_profit_yoy": "利润增速",
            "pe": "PE",
            "pb": "PB",
        }
        return labels.get(field, field)
