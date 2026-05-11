from collections.abc import Mapping
from typing import Any

from app.providers.financial_data.base import FinancialDataProvider
from app.schemas.stock import StockSchema

MOCK_FINANCIAL_DATA: dict[str, dict[str, Any]] = {
    "002594.SZ": {
        "revenue": 424_061_000_000,
        "revenue_yoy": 18.4,
        "net_profit": 30_041_000_000,
        "net_profit_yoy": 22.1,
        "gross_margin": 20.2,
        "net_margin": 7.1,
        "roe": 18.6,
        "operating_cashflow": 45_200_000_000,
        "debt_ratio": 63.4,
        "inventory": 92_500_000_000,
        "accounts_receivable": 61_800_000_000,
        "rd_expense": 16_900_000_000,
        "source": "Mock Financial Data",
    },
    "600519.SH": {
        "revenue": 150_560_000_000,
        "revenue_yoy": 15.8,
        "net_profit": 74_730_000_000,
        "net_profit_yoy": 19.2,
        "gross_margin": 91.3,
        "net_margin": 49.6,
        "roe": 34.1,
        "operating_cashflow": 80_220_000_000,
        "debt_ratio": 20.5,
        "inventory": 42_100_000_000,
        "accounts_receivable": 1_200_000_000,
        "rd_expense": 210_000_000,
        "source": "Mock Financial Data",
    },
    "NVDA": {
        "revenue": 60_922_000_000,
        "revenue_yoy": 126.0,
        "net_profit": 29_760_000_000,
        "net_profit_yoy": 581.0,
        "gross_margin": 72.7,
        "net_margin": 48.8,
        "roe": 69.2,
        "operating_cashflow": 28_090_000_000,
        "debt_ratio": 31.4,
        "inventory": 5_282_000_000,
        "accounts_receivable": 9_999_000_000,
        "rd_expense": 8_675_000_000,
        "source": "Mock Financial Data",
    },
    "0700.HK": {
        "revenue": 609_015_000_000,
        "revenue_yoy": 10.0,
        "net_profit": 115_216_000_000,
        "net_profit_yoy": 36.0,
        "gross_margin": 48.0,
        "net_margin": 18.9,
        "roe": 16.0,
        "operating_cashflow": 221_350_000_000,
        "debt_ratio": 42.0,
        "inventory": None,
        "accounts_receivable": 62_340_000_000,
        "rd_expense": 64_078_000_000,
        "source": "Mock Financial Data",
    },
}


class MockFinancialDataProvider(FinancialDataProvider):
    """Deterministic structured financial data provider for MVP development."""

    def get_financial_data(self, *, stock: StockSchema) -> Mapping[str, Any]:
        data = MOCK_FINANCIAL_DATA.get(stock.symbol)
        if data is None:
            return {
                "revenue": None,
                "revenue_yoy": None,
                "net_profit": None,
                "net_profit_yoy": None,
                "gross_margin": None,
                "net_margin": None,
                "roe": None,
                "operating_cashflow": None,
                "debt_ratio": None,
                "inventory": None,
                "accounts_receivable": None,
                "rd_expense": None,
                "source": "Mock Financial Data",
            }
        return data.copy()
