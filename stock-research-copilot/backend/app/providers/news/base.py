from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from typing import Any

from app.schemas.stock import StockSchema


class NewsProviderError(Exception):
    """Raised when a news provider cannot return a usable response."""


class NewsProvider(ABC):
    """Abstract news provider contract.

    Concrete providers may wrap NewsAPI, 东方财富, Google News, Bing News, or
    other providers later. Provider output is always treated as untrusted until
    NewsService validates it against `NewsItemSchema`.
    """

    @abstractmethod
    def search_news(self, *, stock: StockSchema) -> Sequence[Mapping[str, Any]]:
        """Return raw news metadata for the resolved stock."""
