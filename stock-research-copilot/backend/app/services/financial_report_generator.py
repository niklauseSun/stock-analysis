from app.prompts.stock_report_v1 import MANDATORY_DISCLAIMER
from app.schemas.financial_report import FinancialDataSchema, FinancialRatiosSchema

FINANCIAL_REPORT_VERSION = "financial_report_v1"
FINANCIAL_REPORT_MODEL_NAME = "rule-based-financial-report-v1"


class FinancialReportGenerator:
    """Generate a conservative structured Markdown interpretation of financial data."""

    required_sections: tuple[str, ...] = (
        "财报核心结论",
        "收入增长情况",
        "利润增长情况",
        "盈利质量",
        "现金流质量",
        "资产负债情况",
        "费用和研发投入",
        "主要风险",
        "后续关注事项",
        "风险提示",
    )

    def generate(
        self,
        *,
        stock_name: str,
        symbol: str,
        financial_data: FinancialDataSchema,
        ratios: FinancialRatiosSchema,
    ) -> str:
        data_gap_text = self._data_gap_text(ratios)
        sections = {
            "财报核心结论": self._core_summary(stock_name, symbol, financial_data, data_gap_text),
            "收入增长情况": self._growth_text(
                label="收入",
                amount=financial_data.revenue,
                yoy=financial_data.revenue_yoy,
            ),
            "利润增长情况": self._growth_text(
                label="净利润",
                amount=financial_data.net_profit,
                yoy=financial_data.net_profit_yoy,
            ),
            "盈利质量": self._profitability_text(financial_data),
            "现金流质量": self._cashflow_text(financial_data, ratios),
            "资产负债情况": self._balance_sheet_text(financial_data, ratios),
            "费用和研发投入": self._rd_text(financial_data, ratios),
            "主要风险": self._risk_text(financial_data, ratios),
            "后续关注事项": self._follow_up_text(ratios),
            "风险提示": self._risk_disclaimer(),
        }
        return "\n\n".join(
            f"## {section}\n{sections[section]}" for section in self.required_sections
        )

    def _core_summary(
        self,
        stock_name: str,
        symbol: str,
        financial_data: FinancialDataSchema,
        data_gap_text: str,
    ) -> str:
        revenue_text = self._format_money(financial_data.revenue)
        profit_text = self._format_money(financial_data.net_profit)
        if revenue_text == "数据不足" and profit_text == "数据不足":
            return (
                f"{stock_name}（{symbol}）结构化财务数据不足，"
                f"暂无法形成完整财报解读。{data_gap_text}"
            )
        return (
            f"{stock_name}（{symbol}）本期收入为 {revenue_text}，净利润为 {profit_text}。"
            "以下解读仅基于当前结构化 mock 财务字段，未包含审计附注、分部数据和完整现金流量表。"
            f"{data_gap_text}"
        )

    def _growth_text(self, *, label: str, amount: float | None, yoy: float | None) -> str:
        if amount is None and yoy is None:
            return f"{label}相关数据不足，无法判断增长情况。"
        return f"{label}为 {self._format_money(amount)}，同比变化为 {self._format_percent(yoy)}。"

    def _profitability_text(self, financial_data: FinancialDataSchema) -> str:
        return (
            f"毛利率为 {self._format_percent(financial_data.gross_margin)}，"
            f"净利率为 {self._format_percent(financial_data.net_margin)}，"
            f"ROE 为 {self._format_percent(financial_data.roe)}。"
            "这些指标用于观察盈利能力和权益回报，但需要结合业务结构和会计政策变化进一步核验。"
        )

    def _cashflow_text(
        self,
        financial_data: FinancialDataSchema,
        ratios: FinancialRatiosSchema,
    ) -> str:
        return (
            f"经营性现金流为 {self._format_money(financial_data.operating_cashflow)}，"
            f"经营现金流/净利润为 {self._format_ratio(ratios.cashflow_to_net_profit)}。"
            "该指标可辅助观察利润现金含量，单期波动不宜单独作为判断依据。"
        )

    def _balance_sheet_text(
        self,
        financial_data: FinancialDataSchema,
        ratios: FinancialRatiosSchema,
    ) -> str:
        return (
            f"资产负债率为 {self._format_percent(financial_data.debt_ratio)}，"
            f"存货/收入为 {self._format_percent(ratios.inventory_to_revenue)}，"
            f"应收账款/收入为 {self._format_percent(ratios.accounts_receivable_to_revenue)}。"
            "需要继续观察负债结构、存货周转和回款节奏。"
        )

    def _rd_text(
        self,
        financial_data: FinancialDataSchema,
        ratios: FinancialRatiosSchema,
    ) -> str:
        return (
            f"研发费用为 {self._format_money(financial_data.rd_expense)}，"
            f"研发费用率为 {self._format_percent(ratios.rd_expense_ratio)}。"
            "研发投入需要结合资本化比例、技术路线和业务转化效果一起理解。"
        )

    def _risk_text(
        self,
        financial_data: FinancialDataSchema,
        ratios: FinancialRatiosSchema,
    ) -> str:
        risks: list[str] = []
        if financial_data.revenue_yoy is not None and financial_data.revenue_yoy < 0:
            risks.append("收入同比下降，需要关注需求和价格变化。")
        if financial_data.net_profit_yoy is not None and financial_data.net_profit_yoy < 0:
            risks.append("净利润同比下降，需要关注成本、费用和非经常性因素。")
        if ratios.cashflow_to_net_profit is not None and ratios.cashflow_to_net_profit < 0.8:
            risks.append("经营现金流相对净利润偏弱，需要关注回款和营运资金占用。")
        if financial_data.debt_ratio is not None and financial_data.debt_ratio > 70:
            risks.append("资产负债率较高，需要关注偿债压力和融资成本。")
        if ratios.data_quality_notes:
            risks.append("部分财务字段数据不足，结论完整性受限。")
        if not risks:
            risks.append("当前字段未显示明显单项异常，但仍需结合完整财报和行业背景核验。")
        return "\n".join(f"- {risk}" for risk in risks)

    def _follow_up_text(self, ratios: FinancialRatiosSchema) -> str:
        items = [
            "对比下一期收入、净利润和经营现金流是否延续当前趋势。",
            "结合完整财报附注核验应收、存货、债务和费用口径变化。",
            "关注公司公告、行业政策和竞争格局变化对财务指标的影响。",
        ]
        if ratios.data_quality_notes:
            items.append("补充缺失财务字段后重新生成解读。")
        return "\n".join(f"- {item}" for item in items)

    def _risk_disclaimer(self) -> str:
        return (
            f"{MANDATORY_DISCLAIMER}\n"
            "本财报解读仅基于结构化 mock 数据字段，未覆盖完整年报、审计意见、附注和所有会计科目。"
        )

    def _data_gap_text(self, ratios: FinancialRatiosSchema) -> str:
        if not ratios.data_quality_notes:
            return ""
        return " 数据不足字段：" + "、".join(ratios.data_quality_notes) + "。"

    def _format_money(self, value: float | None) -> str:
        if value is None:
            return "数据不足"
        return f"{value / 100_000_000:.2f} 亿"

    def _format_percent(self, value: float | None) -> str:
        if value is None:
            return "数据不足"
        return f"{value:.2f}%"

    def _format_ratio(self, value: float | None) -> str:
        if value is None:
            return "数据不足"
        return f"{value:.2f}"
