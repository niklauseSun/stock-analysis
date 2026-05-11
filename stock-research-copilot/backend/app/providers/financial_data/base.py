from abc import ABC, abstractmethod
from collections.abc import Mapping
from typing import Any

from app.schemas.stock import StockSchema


class FinancialDataProviderError(Exception):
    """Raised when a financial data provider cannot return usable data."""


class FinancialDataProvider(ABC):
    """Provider contract for structured financial report data."""

    @abstractmethod
    def get_financial_data(self, *, stock: StockSchema) -> Mapping[str, Any]:
        """Return structured financial fields for a normalized stock."""
