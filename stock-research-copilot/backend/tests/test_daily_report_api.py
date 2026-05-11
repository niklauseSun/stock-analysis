from collections.abc import Generator
from datetime import date

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.session import get_db
from app.main import app
from app.models import Base


def test_generate_daily_report_requires_non_empty_watchlist() -> None:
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
        response = client.post("/api/daily-reports/generate")

        assert response.status_code == 422
        assert response.json()["error"]["code"] == "WATCHLIST_EMPTY"
        assert "自选股为空" in response.json()["error"]["message"]
    finally:
        app.dependency_overrides.clear()


def test_generate_and_query_daily_report_for_watchlist() -> None:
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
        create_response = client.post(
            "/api/watchlist",
            json={"symbol": "比亚迪", "group_name": "新能源", "note": "跟踪销量"},
        )
        assert create_response.status_code == 201

        generate_response = client.post("/api/daily-reports/generate")
        assert generate_response.status_code == 201
        payload = generate_response.json()

        assert payload["user_id"] == "mock-user"
        assert payload["model_name"] == "mock-llm"
        assert payload["content"]["format"] == "markdown"
        assert "今日市场概览" in payload["content"]["content"]
        assert "自选股涨跌排行" in payload["content"]["content"]
        assert "风险提示" in payload["content"]["content"]
        assert "不构成任何投资建议、买卖建议或收益承诺" in payload["content"]["content"]
        assert payload["content"]["stock_count"] == 1
        assert payload["content"]["compliance_result"]["risk_level"] == "low"

        latest_response = client.get("/api/daily-reports/latest")
        assert latest_response.status_code == 200
        assert latest_response.json()["id"] == payload["id"]

        report_date = date.fromisoformat(payload["report_date"]).isoformat()
        by_date_response = client.get(f"/api/daily-reports?date={report_date}")
        assert by_date_response.status_code == 200
        assert by_date_response.json()["id"] == payload["id"]
    finally:
        app.dependency_overrides.clear()
