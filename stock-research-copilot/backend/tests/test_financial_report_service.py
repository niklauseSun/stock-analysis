from app.schemas.financial_report import FinancialDataSchema
from app.services.compliance_service import COMPLIANCE_DISCLAIMER
from app.services.financial_ratio_calculator import FinancialRatioCalculator
from app.services.financial_report_generator import FinancialReportGenerator


def test_financial_ratio_calculator_derives_quality_metrics() -> None:
    data = FinancialDataSchema(
        revenue=1000,
        revenue_yoy=12.5,
        net_profit=120,
        net_profit_yoy=8.0,
        gross_margin=23.5,
        net_margin=12.0,
        roe=15.0,
        operating_cashflow=180,
        debt_ratio=45.0,
        inventory=160,
        accounts_receivable=90,
        rd_expense=60,
        source="Test Financial Data",
    )

    ratios = FinancialRatioCalculator().calculate(data)

    assert ratios.cashflow_to_net_profit == 1.5
    assert ratios.inventory_to_revenue == 16.0
    assert ratios.accounts_receivable_to_revenue == 9.0
    assert ratios.rd_expense_ratio == 6.0
    assert ratios.data_quality_notes == []


def test_financial_report_generator_outputs_required_sections_and_data_gaps() -> None:
    data = FinancialDataSchema(
        revenue=1000,
        revenue_yoy=None,
        net_profit=120,
        net_profit_yoy=None,
        gross_margin=23.5,
        net_margin=12.0,
        roe=15.0,
        operating_cashflow=180,
        debt_ratio=45.0,
        inventory=None,
        accounts_receivable=90,
        rd_expense=60,
        source="Test Financial Data",
    )
    ratios = FinancialRatioCalculator().calculate(data)

    report = FinancialReportGenerator().generate(
        stock_name="比亚迪",
        symbol="002594.SZ",
        financial_data=data,
        ratios=ratios,
    )

    for section in FinancialReportGenerator.required_sections:
        assert f"## {section}" in report
    assert "数据不足" in report
    assert COMPLIANCE_DISCLAIMER in report
    assert "买入" not in report
    assert "卖出" not in report
    assert "持有" not in report
