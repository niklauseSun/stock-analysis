from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import text

from app.core.config import Settings, get_settings
from app.db.redis import get_redis_client
from app.db.session import get_engine
from app.schemas.health import HealthResponse, ReadinessResponse

router = APIRouter(tags=["health"])
SettingsDep = Annotated[Settings, Depends(get_settings)]


def build_health_response(settings: Settings) -> HealthResponse:
    """Build a process-level health response without touching dependencies."""

    return HealthResponse(
        status="ok",
        service=settings.app_name,
        environment=settings.environment,
        version="0.1.0",
    )


@router.get("/health", response_model=HealthResponse)
def health(settings: SettingsDep) -> HealthResponse:
    return build_health_response(settings)


@router.get("/healthz", response_model=HealthResponse)
def healthz(settings: SettingsDep) -> HealthResponse:
    return build_health_response(settings)


@router.get("/readyz", response_model=ReadinessResponse)
def readyz(settings: SettingsDep, response: Response) -> ReadinessResponse:
    dependencies = {
        "postgres": _check_postgres(),
        "redis": _check_redis(),
    }
    readiness_status = "ok" if all(value == "ok" for value in dependencies.values()) else "error"
    if readiness_status != "ok":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return ReadinessResponse(
        status=readiness_status,
        service=settings.app_name,
        environment=settings.environment,
        version="0.1.0",
        dependencies=dependencies,
    )


def _check_postgres() -> str:
    try:
        with get_engine().connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception:
        return "error"
    return "ok"


def _check_redis() -> str:
    try:
        get_redis_client().ping()
    except Exception:
        return "error"
    return "ok"
