from typing import Annotated

from fastapi import APIRouter, Depends, Path, Response, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.redis import get_redis_client
from app.db.session import get_db
from app.providers.announcements.mock import MockAnnouncementProvider
from app.providers.market_data.mock import MockMarketDataProvider
from app.providers.news.mock import MockNewsProvider
from app.schemas.risk_event import RiskEventResponse
from app.schemas.watchlist import WatchlistCreateRequest, WatchlistItemResponse
from app.services.announcement_service import AnnouncementService
from app.services.market_data_service import MarketDataService
from app.services.news_service import NewsService
from app.services.risk_event_service import RiskEventService
from app.services.stock_resolver import StockResolver
from app.services.watchlist_service import WatchlistService

router = APIRouter(prefix="/watchlist", tags=["watchlist"])


@router.get("", response_model=list[WatchlistItemResponse])
def list_watchlist(
    session: Annotated[Session, Depends(get_db)],
) -> list[WatchlistItemResponse]:
    service = build_watchlist_service(session)
    return service.list_items()


@router.get("/risk-events", response_model=list[RiskEventResponse])
def list_watchlist_risk_events(
    session: Annotated[Session, Depends(get_db)],
) -> list[RiskEventResponse]:
    service = build_watchlist_risk_event_service(session)
    return service.list_watchlist_risk_events()


@router.post("", response_model=WatchlistItemResponse, status_code=status.HTTP_201_CREATED)
def add_watchlist_item(
    request: WatchlistCreateRequest,
    session: Annotated[Session, Depends(get_db)],
) -> WatchlistItemResponse:
    service = build_watchlist_service(session)
    return service.add_item(
        symbol=request.symbol,
        group_name=request.group_name,
        note=request.note,
    )


@router.delete("/{symbol}", status_code=status.HTTP_204_NO_CONTENT)
def delete_watchlist_item(
    symbol: Annotated[
        str,
        Path(
            min_length=1,
            max_length=128,
            pattern=r".*\S.*",
            description="Stock symbol or name",
        ),
    ],
    session: Annotated[Session, Depends(get_db)],
) -> Response:
    service = build_watchlist_service(session)
    service.delete_item(symbol=symbol)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def build_watchlist_service(session: Session) -> WatchlistService:
    settings = get_settings()
    stock_resolver = StockResolver()
    return WatchlistService(
        session=session,
        stock_resolver=stock_resolver,
        market_data_service=MarketDataService(
            provider=MockMarketDataProvider(),
            redis_client=get_redis_client(),
            cache_ttl_seconds=settings.market_data_cache_ttl_seconds,
            stock_resolver=stock_resolver,
        ),
    )


def build_watchlist_risk_event_service(session: Session) -> RiskEventService:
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
