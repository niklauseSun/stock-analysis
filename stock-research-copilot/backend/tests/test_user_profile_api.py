from collections.abc import Generator

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.session import get_db
from app.main import app
from app.models import Base, UserProfile


def test_user_profile_get_returns_default_and_put_persists_profile() -> None:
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
        default_response = client.get("/api/user/profile")
        assert default_response.status_code == 200
        default_payload = default_response.json()
        assert default_payload["user_id"] == "mock-user"
        assert default_payload["market_preference"] == "ALL"
        assert default_payload["industries"] == []
        assert default_payload["investment_style"] == "long_term"
        assert default_payload["risk_profile"] == "balanced"
        assert default_payload["focus_factors"] == ["financials", "risk"]

        update_response = client.put(
            "/api/user/profile",
            json={
                "market_preference": "CN",
                "industries": ["新能源车", "半导体", "新能源车"],
                "investment_style": "growth",
                "risk_profile": "conservative",
                "focus_factors": ["financials", "valuation", "risk"],
            },
        )
        assert update_response.status_code == 200
        payload = update_response.json()
        assert payload["market_preference"] == "CN"
        assert payload["industries"] == ["新能源车", "半导体"]
        assert payload["investment_style"] == "growth"
        assert payload["risk_profile"] == "conservative"
        assert payload["focus_factors"] == ["financials", "valuation", "risk"]

        with session_factory() as session:
            profiles = session.scalars(select(UserProfile)).all()

        assert len(profiles) == 1
        assert profiles[0].user_id == "mock-user"
        assert profiles[0].industries == ["新能源车", "半导体"]
    finally:
        app.dependency_overrides.clear()


def test_user_profile_put_rejects_invalid_enum_values() -> None:
    response = TestClient(app).put(
        "/api/user/profile",
        json={
            "market_preference": "CN",
            "industries": [],
            "investment_style": "momentum",
            "risk_profile": "balanced",
            "focus_factors": ["risk"],
        },
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
