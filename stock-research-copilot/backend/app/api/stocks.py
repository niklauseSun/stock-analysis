from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.redis import get_redis_client
from app.db.session import get_db
from app.providers.announcements.mock import MockAnnouncementProvider
from app.providers.financial_data.mock import MockFinancialDataProvider
from app.providers.market_data.mock import MockMarketDataProvider
from app.providers.news.mock import MockNewsProvider
from app.providers.peer_stocks.mock import MockPeerStockProvider
from app.schemas.analysis import StockAnalysisRequest, StockAnalysisResponse
from app.schemas.announcement import AnnouncementSchema
from app.schemas.financial_report import FinancialReportResponse
from app.schemas.industry_comparison import IndustryComparisonResponse
from app.schemas.market_data import MarketDataSchema
from app.schemas.news import NewsItemSchema
from app.schemas.risk_event import RiskEventResponse
from app.schemas.stock import StockSchema
from app.services.announcement_service import AnnouncementService
from app.services.financial_report_service import FinancialReportService
from app.services.industry_compare_service import IndustryCompareService
from app.services.llm_service import LLMService, build_llm_provider
from app.services.market_data_service import MarketDataService
from app.services.news_service import NewsService
from app.services.risk_event_service import RiskEventService
from app.services.stock_analysis_service import StockAnalysisService
from app.services.stock_resolver import StockResolver

router = APIRouter(prefix="/stocks", tags=["stocks"])


@router.get("/search", response_model=StockSchema)
def search_stock(
    keyword: Annotated[
        str,
        Query(
            min_length=1,
            max_length=128,
            pattern=r".*\S.*",
            description="Stock symbol or company name",
        ),
    ],
) -> StockSchema:
    resolver = StockResolver()
    return resolver.resolve(keyword)


@router.post("/analyze", response_model=StockAnalysisResponse)
def analyze_stock(
    request: StockAnalysisRequest,
    session: Annotated[Session, Depends(get_db)],
) -> StockAnalysisResponse:
    service = build_stock_analysis_service(session)
    return service.analyze(
        query=request.query,
        market=request.market,
        report_type=request.report_type,
    )


@router.get("/{symbol}/market-data", response_model=MarketDataSchema)
def get_market_data(
    symbol: Annotated[
        str,
        Path(min_length=1, max_length=128, pattern=r".*\S.*", description="Stock symbol"),
    ],
) -> MarketDataSchema:
    settings = get_settings()
    service = MarketDataService(
        provider=MockMarketDataProvider(),
        redis_client=get_redis_client(),
        cache_ttl_seconds=settings.market_data_cache_ttl_seconds,
    )
    return service.get_market_data(symbol)


@router.get("/{symbol}/news", response_model=list[NewsItemSchema])
def list_stock_news(
    symbol: Annotated[
        str,
        Path(min_length=1, max_length=128, pattern=r".*\S.*", description="Stock symbol"),
    ],
) -> list[NewsItemSchema]:
    settings = get_settings()
    service = NewsService(
        provider=MockNewsProvider(),
        redis_client=get_redis_client(),
        cache_ttl_seconds=settings.news_cache_ttl_seconds,
    )
    return service.list_news(symbol)


@router.get("/{symbol}/announcements", response_model=list[AnnouncementSchema])
def list_stock_announcements(
    symbol: Annotated[
        str,
        Path(min_length=1, max_length=128, pattern=r".*\S.*", description="Stock symbol"),
    ],
    lookback_days: Annotated[
        int | None,
        Query(ge=30, le=90, description="Announcement lookback window in days"),
    ] = None,
) -> list[AnnouncementSchema]:
    settings = get_settings()
    service = AnnouncementService(
        provider=MockAnnouncementProvider(),
        redis_client=get_redis_client(),
        cache_ttl_seconds=settings.announcement_cache_ttl_seconds,
        lookback_days=lookback_days or settings.announcement_lookback_days,
    )
    return service.list_announcements(symbol)


@router.get("/{symbol}/risk-events", response_model=list[RiskEventResponse])
def list_stock_risk_events(
    symbol: Annotated[
        str,
        Path(min_length=1, max_length=128, pattern=r".*\S.*", description="Stock symbol"),
    ],
    session: Annotated[Session, Depends(get_db)],
) -> list[RiskEventResponse]:
    service = build_risk_event_service(session)
    return service.list_stock_risk_events(symbol)


@router.get("/{symbol}/financial-report", response_model=FinancialReportResponse)
def get_financial_report(
    symbol: Annotated[
        str,
        Path(min_length=1, max_length=128, pattern=r".*\S.*", description="Stock symbol"),
    ],
    session: Annotated[Session, Depends(get_db)],
) -> FinancialReportResponse:
    service = build_financial_report_service(session)
    return service.generate(symbol)


@router.get("/{symbol}/industry-comparison", response_model=IndustryComparisonResponse)
def get_industry_comparison(
    symbol: Annotated[
        str,
        Path(min_length=1, max_length=128, pattern=r".*\S.*", description="Stock symbol"),
    ],
) -> IndustryComparisonResponse:
    service = build_industry_compare_service()
    return service.compare(symbol)


def build_stock_analysis_service(session: Session) -> StockAnalysisService:
    settings = get_settings()
    stock_resolver = StockResolver()
    redis_client = get_redis_client()

    return StockAnalysisService(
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
        llm_service=LLMService(
            provider=build_llm_provider(settings),
            session=session,
        ),
    )


def build_risk_event_service(session: Session) -> RiskEventService:
    settings = get_settings()
    stock_resolver = StockResolver()
    redis_client = get_redis_client()

    return RiskEventService(
        session=session,
        stock_resolver=stock_resolver,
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
    )


def build_financial_report_service(session: Session) -> FinancialReportService:
    stock_resolver = StockResolver()
    return FinancialReportService(
        session=session,
        stock_resolver=stock_resolver,
        financial_data_provider=MockFinancialDataProvider(),
    )


def build_industry_compare_service() -> IndustryCompareService:
    return IndustryCompareService(
        stock_resolver=StockResolver(),
        peer_stock_provider=MockPeerStockProvider(),
    )
