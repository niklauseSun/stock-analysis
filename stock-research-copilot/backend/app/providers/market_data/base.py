from abc import ABC, abstractmethod
from collections.abc import Mapping
from typing import Any


class MarketDataProviderError(Exception):
    """Raised when a market data provider cannot return a usable response."""


class MarketDataProvider(ABC):
    """Abstract market data provider contract.

    Concrete providers may wrap AkShare, Tushare, Yahoo Finance, or other data
    sources later. Raw provider responses must be validated by the service layer
    before being returned or used in prompts.
    """

    @abstractmethod
    def get_market_data(self, symbol: str) -> Mapping[str, Any]:
        """Return raw market data for a normalized symbol."""
