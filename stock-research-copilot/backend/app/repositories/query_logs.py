from app.models import QueryLog
from app.repositories.base import BaseRepository


class QueryLogRepository(BaseRepository[QueryLog]):
    """Repository for query audit logs."""

    model = QueryLog

    def create(
        self,
        *,
        query: str,
        symbol: str,
        status: str,
        latency_ms: int | None = None,
        user_id: str | None = None,
        error_message: str | None = None,
    ) -> QueryLog:
        query_log = QueryLog(
            query=query,
            symbol=symbol.strip().upper(),
            user_id=user_id,
            status=status,
            error_message=error_message,
            latency_ms=latency_ms,
        )
        return self.add(query_log)
