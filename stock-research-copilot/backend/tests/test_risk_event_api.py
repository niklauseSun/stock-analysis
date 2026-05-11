from collections.abc import Generator

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.session import get_db
from app.main import app
from app.models import Base


def test_stock_risk_events_api_returns_rule_based_events() -> None:
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)

    def override_get_db() -> Generator[Session, None, None]:
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)

    try:
        response = client.get("/api/stocks/002594/risk-events")

        assert response.status_code == 200
        payload = response.json()
        assert any(event["event_type"] == "问询函" for event in payload)
        assert all(event["source"] for event in payload)
        assert all(event["published_at"] for event in payload)
        assert all("风险线索" in event["summary"] for event in payload)
    finally:
        app.dependency_overrides.clear()


def test_watchlist_risk_events_api_uses_current_watchlist() -> None:
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)

    def override_get_db() -> Generator[Session, None, None]:
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)

    try:
        empty_response = client.get("/api/watchlist/risk-events")
        assert empty_response.status_code == 200
        assert empty_response.json() == []

        create_response = client.post("/api/watchlist", json={"symbol": "比亚迪"})
        assert create_response.status_code == 201

        response = client.get("/api/watchlist/risk-events")

        assert response.status_code == 200
        payload = response.json()
        assert all(event["symbol"] == "002594.SZ" for event in payload)
        assert any(event["risk_level"] in {"medium", "high"} for event in payload)
    finally:
        app.dependency_overrides.clear()
