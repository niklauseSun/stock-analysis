from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Path, status
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.session import get_db
from app.repositories.reports import ReportRepository
from app.schemas.analysis import AIReportSchema, StockAnalysisResponse
from app.schemas.announcement import AnnouncementSchema
from app.schemas.compliance import ComplianceResult
from app.schemas.market_data import MarketDataSchema
from app.schemas.news import NewsItemSchema
from app.services.stock_resolver import StockResolver

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/{report_id}", response_model=StockAnalysisResponse)
def get_report(
    report_id: Annotated[UUID, Path(description="Persisted stock report ID")],
    session: Annotated[Session, Depends(get_db)],
) -> StockAnalysisResponse:
    """Return a persisted stock analysis report in the analyze API response shape."""

    report = ReportRepository(session).get_by_id(report_id)
    if report is None:
        raise AppError(
            code="REPORT_NOT_FOUND",
            message="Report not found",
            status_code=status.HTTP_404_NOT_FOUND,
            details={"report_id": str(report_id)},
        )

    stock = StockResolver().resolve(report.symbol)
    return StockAnalysisResponse(
        report_id=report.id,
        stock=stock,
        market_data=MarketDataSchema.model_validate(report.market_data),
        news=[NewsItemSchema.model_validate(item) for item in report.news],
        announcements=[
            AnnouncementSchema.model_validate(item) for item in report.announcements
        ],
        ai_report=AIReportSchema.model_validate(report.ai_report),
        compliance_result=ComplianceResult.model_validate(report.compliance_result),
        created_at=report.created_at,
    )
