from sqlalchemy import select

from app.models import TradeRecord
from app.repositories.base import BaseRepository


class TradeRecordRepository(BaseRepository[TradeRecord]):
    """Repository for mock-user trade records."""

    model = TradeRecord

    def create(
        self,
        *,
        user_id: str,
        symbol: str,
        name: str,
        side: str,
        price: float,
        quantity: float,
        fee: float,
        traded_at,
        note: str | None,
    ) -> TradeRecord:
        record = TradeRecord(
            user_id=user_id,
            symbol=symbol.strip().upper(),
            name=name.strip(),
            side=side,
            price=price,
            quantity=quantity,
            fee=fee,
            traded_at=traded_at,
            note=note.strip() if note else None,
        )
        return self.add(record)

    def create_many(self, records: list[TradeRecord]) -> list[TradeRecord]:
        self.session.add_all(records)
        self.session.flush()
        return records

    def list_by_user(self, user_id: str) -> list[TradeRecord]:
        statement = (
            select(TradeRecord)
            .where(TradeRecord.user_id == user_id)
            .order_by(TradeRecord.traded_at.desc(), TradeRecord.created_at.desc())
        )
        return list(self.session.scalars(statement).all())

    def list_by_user_chronological(self, user_id: str) -> list[TradeRecord]:
        statement = (
            select(TradeRecord)
            .where(TradeRecord.user_id == user_id)
            .order_by(TradeRecord.traded_at.asc(), TradeRecord.created_at.asc())
        )
        return list(self.session.scalars(statement).all())
