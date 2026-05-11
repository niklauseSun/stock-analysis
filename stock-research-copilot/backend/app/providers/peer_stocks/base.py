from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from typing import Any

from app.schemas.stock import StockSchema


class PeerStockProviderError(Exception):
    """Raised when a peer stock provider cannot return a usable comparison set."""


class PeerStockProvider(ABC):
    """Provider contract for mock or real industry peer comparison data."""

    @abstractmethod
    def get_peers(self, *, stock: StockSchema) -> Sequence[Mapping[str, Any]]:
        """Return target and peer rows for the normalized stock."""
