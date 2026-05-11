from uuid import UUID

from app.models import StockReport
from app.repositories.base import BaseRepository


class ReportRepository(BaseRepository[StockReport]):
    """Read repository for persisted stock research reports."""

    model = StockReport

    def get_by_id(self, report_id: UUID) -> StockReport | None:
        """Fetch a report from stock_reports by its primary key."""

        return self.get(report_id)
