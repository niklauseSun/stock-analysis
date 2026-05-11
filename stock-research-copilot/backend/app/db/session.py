from collections.abc import Generator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


@lru_cache
def get_engine() -> Engine:
    """Create the SQLAlchemy engine from the configured DATABASE_URL."""

    settings = get_settings()
    return create_engine(settings.database_dsn, pool_pre_ping=True)


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    """Create a cached session factory for request-scoped DB sessions."""

    return sessionmaker(autocommit=False, autoflush=False, bind=get_engine())


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that provides one database session per request."""

    db = get_session_factory()()
    try:
        yield db
    finally:
        db.close()
