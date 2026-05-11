from sqlalchemy import select

from app.models import Stock
from app.repositories.base import BaseRepository


class StockRepository(BaseRepository[Stock]):
    """Repository for stock master data."""

    model = Stock

    def create(
        self,
        *,
        symbol: str,
        name: str,
        market: str,
        exchange: str,
        industry: str | None,
        currency: str,
    ) -> Stock:
        stock = Stock(
            symbol=symbol.strip().upper(),
            name=name,
            market=market.strip().upper(),
            exchange=exchange.strip().upper(),
            industry=industry,
            currency=currency.strip().upper(),
        )
        return self.add(stock)

    def get_by_symbol(
        self,
        symbol: str,
        *,
        market: str | None = None,
        exchange: str | None = None,
    ) -> Stock | None:
        statement = select(Stock).where(Stock.symbol == symbol.strip().upper())
        if market:
            statement = statement.where(Stock.market == market.strip().upper())
        if exchange:
            statement = statement.where(Stock.exchange == exchange.strip().upper())

        return self.session.scalars(statement).first()
