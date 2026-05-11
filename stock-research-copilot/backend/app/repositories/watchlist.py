from sqlalchemy import delete, select

from app.models import WatchlistItem
from app.repositories.base import BaseRepository


class WatchlistRepository(BaseRepository[WatchlistItem]):
    """Repository for mock-user watchlist records."""

    model = WatchlistItem

    def create(
        self,
        *,
        user_id: str,
        symbol: str,
        group_name: str = "默认",
        note: str | None = None,
    ) -> WatchlistItem:
        item = WatchlistItem(
            user_id=user_id,
            symbol=symbol.strip().upper(),
            group_name=group_name.strip() or "默认",
            note=note.strip() if note else None,
        )
        return self.add(item)

    def get_by_user_symbol(self, *, user_id: str, symbol: str) -> WatchlistItem | None:
        statement = select(WatchlistItem).where(
            WatchlistItem.user_id == user_id,
            WatchlistItem.symbol == symbol.strip().upper(),
        )
        return self.session.scalar(statement)

    def list_by_user(self, user_id: str) -> list[WatchlistItem]:
        statement = (
            select(WatchlistItem)
            .where(WatchlistItem.user_id == user_id)
            .order_by(WatchlistItem.group_name.asc(), WatchlistItem.created_at.desc())
        )
        return list(self.session.scalars(statement).all())

    def delete_by_user_symbol(self, *, user_id: str, symbol: str) -> bool:
        statement = delete(WatchlistItem).where(
            WatchlistItem.user_id == user_id,
            WatchlistItem.symbol == symbol.strip().upper(),
        )
        result = self.session.execute(statement)
        self.session.flush()
        return bool(result.rowcount)
