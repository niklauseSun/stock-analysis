from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.redis import get_redis_client
from app.db.session import get_db
from app.providers.announcements.mock import MockAnnouncementProvider
from app.providers.market_data.mock import MockMarketDataProvider
from app.providers.news.mock import MockNewsProvider
from app.schemas.daily_report import DailyReportResponse
from app.services.announcement_service import AnnouncementService
from app.services.daily_report_generator import DailyReportGenerator
from app.services.daily_report_service import DailyReportService
from app.services.llm_service import LLMService, build_llm_provider
from app.services.market_data_service import MarketDataService
from app.services.news_service import NewsService
from app.services.stock_resolver import StockResolver

router = APIRouter(prefix="/daily-reports", tags=["daily-reports"])


@router.post("/generate", response_model=DailyReportResponse, status_code=status.HTTP_201_CREATED)
def generate_daily_report(
    session: Annotated[Session, Depends(get_db)],
) -> DailyReportResponse:
    service = build_daily_report_service(session)
    return service.generate()


@router.get("/latest", response_model=DailyReportResponse)
def get_latest_daily_report(
    session: Annotated[Session, Depends(get_db)],
) -> DailyReportResponse:
    service = build_daily_report_service(session)
    return service.get_latest()


@router.get("", response_model=DailyReportResponse)
def get_daily_report_by_date(
    report_date: Annotated[date, Query(alias="date", description="Report date in YYYY-MM-DD")],
    session: Annotated[Session, Depends(get_db)],
) -> DailyReportResponse:
    service = build_daily_report_service(session)
    return service.get_by_date(report_date=report_date)


def build_daily_report_service(session: Session) -> DailyReportService:
    settings = get_settings()
    stock_resolver = StockResolver()
    redis_client = get_redis_client()
    llm_service = LLMService(
        provider=build_llm_provider(settings),
        session=session,
    )

    return DailyReportService(
        session=session,
        stock_resolver=stock_resolver,
        market_data_service=MarketDataService(
            provider=MockMarketDataProvider(),
            redis_client=redis_client,
            cache_ttl_seconds=settings.market_data_cache_ttl_seconds,
            stock_resolver=stock_resolver,
        ),
        news_service=NewsService(
            provider=MockNewsProvider(),
            redis_client=redis_client,
            cache_ttl_seconds=settings.news_cache_ttl_seconds,
            stock_resolver=stock_resolver,
        ),
        announcement_service=AnnouncementService(
            provider=MockAnnouncementProvider(),
            redis_client=redis_client,
            cache_ttl_seconds=settings.announcement_cache_ttl_seconds,
            lookback_days=settings.announcement_lookback_days,
            stock_resolver=stock_resolver,
        ),
        generator=DailyReportGenerator(llm_service=llm_service),
    )
