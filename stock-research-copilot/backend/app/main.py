from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.agents import router as agents_router
from app.api.daily_reports import router as daily_reports_router
from app.api.reports import router as reports_router
from app.api.stocks import router as stocks_router
from app.api.trades import router as trades_router
from app.api.user import router as user_router
from app.api.v1.health import build_health_response
from app.api.v1.router import api_router
from app.api.watchlist import router as watchlist_router
from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.core.logger import get_logger, setup_logging
from app.schemas.health import HealthResponse


def create_app() -> FastAPI:
    settings = get_settings()
    setup_logging(settings.log_level)
    logger = get_logger(__name__)

    app = FastAPI(
        title=settings.app_name,
        description="Research assistance API for Stock Research Copilot.",
        version="0.1.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)
    for api_prefix in ("/api", "/api/v1"):
        app.include_router(agents_router, prefix=api_prefix)
        app.include_router(daily_reports_router, prefix=api_prefix)
        app.include_router(reports_router, prefix=api_prefix)
        app.include_router(stocks_router, prefix=api_prefix)
        app.include_router(trades_router, prefix=api_prefix)
        app.include_router(user_router, prefix=api_prefix)
        app.include_router(watchlist_router, prefix=api_prefix)
    app.include_router(api_router, prefix="/api/v1")

    @app.get("/health", response_model=HealthResponse, tags=["health"])
    def root_health() -> HealthResponse:
        return build_health_response(settings)

    @app.get("/healthz", response_model=HealthResponse, tags=["health"])
    def root_healthz() -> HealthResponse:
        return build_health_response(settings)

    logger.info("FastAPI application initialized in %s mode", settings.environment)
    return app


app = create_app()
