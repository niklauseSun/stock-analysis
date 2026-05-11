from datetime import date
from typing import Any

from sqlalchemy import select

from app.models import DailyReport
from app.repositories.base import BaseRepository


class DailyReportRepository(BaseRepository[DailyReport]):
    """Repository for watchlist-based daily AI reports."""

    model = DailyReport

    def create(
        self,
        *,
        user_id: str,
        report_date: date | str,
        content: dict[str, Any],
        model_name: str,
    ) -> DailyReport:
        report = DailyReport(
            user_id=user_id,
            report_date=self._coerce_report_date(report_date),
            content=content,
            model_name=model_name,
        )
        return self.add(report)

    def get_latest_by_user(self, user_id: str) -> DailyReport | None:
        statement = (
            select(DailyReport)
            .where(DailyReport.user_id == user_id)
            .order_by(DailyReport.created_at.desc(), DailyReport.id.desc())
            .limit(1)
        )
        return self.session.scalar(statement)

    def get_by_user_date(self, *, user_id: str, report_date: date | str) -> DailyReport | None:
        statement = (
            select(DailyReport)
            .where(
                DailyReport.user_id == user_id,
                DailyReport.report_date == self._coerce_report_date(report_date),
            )
            .order_by(DailyReport.created_at.desc(), DailyReport.id.desc())
            .limit(1)
        )
        return self.session.scalar(statement)

    def _coerce_report_date(self, value: date | str) -> date:
        if isinstance(value, date):
            return value
        return date.fromisoformat(value)
