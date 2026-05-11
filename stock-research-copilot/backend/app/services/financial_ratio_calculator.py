from app.schemas.financial_report import FinancialDataSchema, FinancialRatiosSchema


class FinancialRatioCalculator:
    """Calculate derived financial ratios from structured report data."""

    required_fields: tuple[str, ...] = (
        "revenue",
        "revenue_yoy",
        "net_profit",
        "net_profit_yoy",
        "gross_margin",
        "net_margin",
        "roe",
        "operating_cashflow",
        "debt_ratio",
        "inventory",
        "accounts_receivable",
        "rd_expense",
    )

    def calculate(self, financial_data: FinancialDataSchema) -> FinancialRatiosSchema:
        revenue = financial_data.revenue
        net_profit = financial_data.net_profit

        return FinancialRatiosSchema(
            cashflow_to_net_profit=self._ratio(
                financial_data.operating_cashflow,
                net_profit,
                scale=1,
            ),
            inventory_to_revenue=self._ratio(financial_data.inventory, revenue),
            accounts_receivable_to_revenue=self._ratio(
                financial_data.accounts_receivable,
                revenue,
            ),
            rd_expense_ratio=self._ratio(financial_data.rd_expense, revenue),
            data_quality_notes=self._data_quality_notes(financial_data),
        )

    def _ratio(
        self,
        numerator: float | None,
        denominator: float | None,
        *,
        scale: int = 100,
    ) -> float | None:
        if numerator is None or denominator in (None, 0):
            return None
        return round(numerator / denominator * scale, 2)

    def _data_quality_notes(self, financial_data: FinancialDataSchema) -> list[str]:
        notes: list[str] = []
        for field_name in self.required_fields:
            if getattr(financial_data, field_name) is None:
                notes.append(f"{field_name} 数据不足")
        return notes
