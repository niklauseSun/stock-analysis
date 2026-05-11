from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.redis import get_redis_client
from app.db.session import get_db
from app.providers.announcements.mock import MockAnnouncementProvider
from app.providers.financial_data.mock import MockFinancialDataProvider
from app.providers.market_data.mock import MockMarketDataProvider
from app.providers.news.mock import MockNewsProvider
from app.providers.peer_stocks.mock import MockPeerStockProvider
from app.schemas.agent import StockResearchAgentRequest, StockResearchAgentResponse
from app.services.announcement_service import AnnouncementService
from app.services.industry_compare_service import IndustryCompareService
from app.services.llm_service import LLMService, build_llm_provider
from app.services.market_data_service import MarketDataService
from app.services.news_service import NewsService
from app.services.risk_event_service import RiskEventService
from app.services.stock_research_graph import StockResearchGraph
from app.services.stock_resolver import StockResolver

router = APIRouter(prefix="/agents", tags=["agents"])


@router.post("/stock-research", response_model=StockResearchAgentResponse)
def run_stock_research_agent(
    request: StockResearchAgentRequest,
    session: Annotated[Session, Depends(get_db)],
) -> StockResearchAgentResponse:
    graph = build_stock_research_graph(session)
    return graph.run(
        query=request.query,
        market=request.market,
        report_type=request.report_type,
    )


def build_stock_research_graph(session: Session) -> StockResearchGraph:
    settings = get_settings()
    stock_resolver = StockResolver()
    redis_client = get_redis_client()

    market_data_service = MarketDataService(
        provider=MockMarketDataProvider(),
        redis_client=redis_client,
        cache_ttl_seconds=settings.market_data_cache_ttl_seconds,
        stock_resolver=stock_resolver,
    )
    news_service = NewsService(
        provider=MockNewsProvider(),
        redis_client=redis_client,
        cache_ttl_seconds=settings.news_cache_ttl_seconds,
        stock_resolver=stock_resolver,
    )
    announcement_service = AnnouncementService(
        provider=MockAnnouncementProvider(),
        redis_client=redis_client,
        cache_ttl_seconds=settings.announcement_cache_ttl_seconds,
        lookback_days=settings.announcement_lookback_days,
        stock_resolver=stock_resolver,
    )

    return StockResearchGraph(
        session=session,
        stock_resolver=stock_resolver,
        market_data_service=market_data_service,
        news_service=news_service,
        announcement_service=announcement_service,
        financial_data_provider=MockFinancialDataProvider(),
        industry_compare_service=IndustryCompareService(
            stock_resolver=stock_resolver,
            peer_stock_provider=MockPeerStockProvider(),
        ),
        risk_event_service=RiskEventService(
            session=session,
            stock_resolver=stock_resolver,
            news_service=news_service,
            announcement_service=announcement_service,
        ),
        llm_service=LLMService(
            provider=build_llm_provider(settings),
            session=session,
        ),
    )
