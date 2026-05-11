from typing import Any

from sqlalchemy import select

from app.models import StockReport
from app.repositories.base import BaseRepository


class StockReportRepository(BaseRepository[StockReport]):
    """Repository for persisted AI research reports."""

    model = StockReport

    def create(
        self,
        *,
        symbol: str,
        report_type: str,
        input_query: str,
        market_data: dict[str, Any],
        news: list[dict[str, Any]],
        announcements: list[dict[str, Any]],
        ai_report: dict[str, Any],
        compliance_result: dict[str, Any],
        model_name: str,
        prompt_version: str,
        user_id: str | None = None,
    ) -> StockReport:
        report = StockReport(
            user_id=user_id,
            symbol=symbol.strip().upper(),
            report_type=report_type,
            input_query=input_query,
            market_data=market_data,
            news=news,
            announcements=announcements,
            ai_report=ai_report,
            compliance_result=compliance_result,
            model_name=model_name,
            prompt_version=prompt_version,
        )
        return self.add(report)

    def list_by_symbol(self, symbol: str, *, limit: int = 20) -> list[StockReport]:
        statement = (
            select(StockReport)
            .where(StockReport.symbol == symbol.strip().upper())
            .order_by(StockReport.created_at.desc())
            .limit(limit)
        )
        return list(self.session.scalars(statement).all())
