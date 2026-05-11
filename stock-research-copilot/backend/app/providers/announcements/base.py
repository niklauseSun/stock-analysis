from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from typing import Any

from app.schemas.stock import StockSchema


class AnnouncementProviderError(Exception):
    """Raised when an announcement provider cannot return a usable response."""


class AnnouncementProvider(ABC):
    """Abstract announcement provider contract.

    Future providers may wrap 巨潮资讯, 上交所, 深交所, SEC EDGAR, or other
    filing sources. Provider output is treated as untrusted until validated by
    AnnouncementService.
    """

    @abstractmethod
    def list_announcements(self, *, stock: StockSchema) -> Sequence[Mapping[str, Any]]:
        """Return raw announcement metadata for the resolved stock."""
