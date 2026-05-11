from datetime import datetime

from sqlalchemy import select

from app.models import RiskEvent
from app.repositories.base import BaseRepository
from app.schemas.risk_event import RiskLevel, RiskSourceType


class RiskEventRepository(BaseRepository[RiskEvent]):
    """Repository for rule-detected risk event records."""

    model = RiskEvent

    def create_or_get(
        self,
        *,
        symbol: str,
        event_type: str,
        risk_level: RiskLevel,
        summary: str,
        source_type: RiskSourceType,
        source: str,
        source_title: str,
        source_url: str,
        published_at: datetime | str,
        matched_keywords: list[str],
    ) -> RiskEvent:
        existing = self.get_existing(
            symbol=symbol,
            event_type=event_type,
            source_type=source_type,
            source_url=source_url,
        )
        if existing is not None:
            return existing

        event = RiskEvent(
            symbol=symbol.strip().upper(),
            event_type=event_type,
            risk_level=risk_level,
            summary=summary,
            source_type=source_type,
            source=source,
            source_title=source_title,
            source_url=source_url,
            published_at=self._coerce_datetime(published_at),
            matched_keywords=matched_keywords,
        )
        return self.add(event)

    def get_existing(
        self,
        *,
        symbol: str,
        event_type: str,
        source_type: RiskSourceType,
        source_url: str,
    ) -> RiskEvent | None:
        statement = select(RiskEvent).where(
            RiskEvent.symbol == symbol.strip().upper(),
            RiskEvent.event_type == event_type,
            RiskEvent.source_type == source_type,
            RiskEvent.source_url == source_url,
        )
        return self.session.scalar(statement)

    def list_by_symbol(self, symbol: str, *, limit: int = 50) -> list[RiskEvent]:
        statement = (
            select(RiskEvent)
            .where(RiskEvent.symbol == symbol.strip().upper())
            .order_by(RiskEvent.published_at.desc(), RiskEvent.created_at.desc())
            .limit(limit)
        )
        return list(self.session.scalars(statement).all())

    def list_by_symbols(self, symbols: list[str], *, limit: int = 100) -> list[RiskEvent]:
        normalized_symbols = [symbol.strip().upper() for symbol in symbols]
        if not normalized_symbols:
            return []

        statement = (
            select(RiskEvent)
            .where(RiskEvent.symbol.in_(normalized_symbols))
            .order_by(RiskEvent.published_at.desc(), RiskEvent.created_at.desc())
            .limit(limit)
        )
        return list(self.session.scalars(statement).all())

    def _coerce_datetime(self, value: datetime | str) -> datetime:
        if isinstance(value, datetime):
            return value
        return datetime.fromisoformat(value)
