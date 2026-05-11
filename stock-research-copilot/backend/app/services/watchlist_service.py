from typing import Protocol

from fastapi import status
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import WatchlistItem
from app.repositories.watchlist import WatchlistRepository
from app.schemas.market_data import MarketDataSchema
from app.schemas.watchlist import WatchlistItemResponse
from app.services.stock_resolver import StockResolver

MOCK_USER_ID = "mock-user"
DEFAULT_GROUP_NAME = "默认"
RISK_LABEL_PLACEHOLDER = "待评估"


class MarketDataClient(Protocol):
    def get_market_data(self, symbol: str) -> MarketDataSchema:
        """Return validated market data for a normalized symbol."""


class WatchlistService:
    """Manage mock-user watchlist items and enrich them with market data."""

    def __init__(
        self,
        *,
        session: Session,
        stock_resolver: StockResolver,
        market_data_service: MarketDataClient,
        repository: WatchlistRepository | None = None,
    ) -> None:
        self.session = session
        self.stock_resolver = stock_resolver
        self.market_data_service = market_data_service
        self.repository = repository or WatchlistRepository(session)

    def list_items(self, *, user_id: str = MOCK_USER_ID) -> list[WatchlistItemResponse]:
        items = self.repository.list_by_user(user_id)
        return [self._to_response(item) for item in items]

    def add_item(
        self,
        *,
        symbol: str,
        group_name: str = DEFAULT_GROUP_NAME,
        note: str | None = None,
        user_id: str = MOCK_USER_ID,
    ) -> WatchlistItemResponse:
        stock = self.stock_resolver.resolve(symbol)
        if self.repository.get_by_user_symbol(user_id=user_id, symbol=stock.symbol) is not None:
            raise AppError(
                code="WATCHLIST_ITEM_EXISTS",
                message="Stock already exists in watchlist",
                status_code=status.HTTP_409_CONFLICT,
                details={"symbol": stock.symbol},
            )

        item = self.repository.create(
            user_id=user_id,
            symbol=stock.symbol,
            group_name=group_name or DEFAULT_GROUP_NAME,
            note=note,
        )
        self.session.commit()
        self.session.refresh(item)
        return self._to_response(item)

    def delete_item(self, *, symbol: str, user_id: str = MOCK_USER_ID) -> None:
        stock = self.stock_resolver.resolve(symbol)
        deleted = self.repository.delete_by_user_symbol(user_id=user_id, symbol=stock.symbol)
        if not deleted:
            self.session.rollback()
            raise AppError(
                code="WATCHLIST_ITEM_NOT_FOUND",
                message="Watchlist item not found",
                status_code=status.HTTP_404_NOT_FOUND,
                details={"symbol": stock.symbol},
            )
        self.session.commit()

    def _to_response(self, item: WatchlistItem) -> WatchlistItemResponse:
        stock = self.stock_resolver.resolve(item.symbol)
        market_data = self.market_data_service.get_market_data(stock.symbol)
        return WatchlistItemResponse(
            id=item.id,
            user_id=item.user_id,
            symbol=item.symbol,
            group_name=item.group_name,
            note=item.note,
            created_at=item.created_at,
            stock=stock,
            market_data=market_data,
            risk_label=RISK_LABEL_PLACEHOLDER,
        )
