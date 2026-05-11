from collections.abc import Generator

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.session import get_db
from app.main import app
from app.models import Base


def test_watchlist_crud_flow_with_market_data() -> None:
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
        empty_response = client.get("/api/watchlist")
        assert empty_response.status_code == 200
        assert empty_response.json() == []

        create_response = client.post(
            "/api/watchlist",
            json={"symbol": "比亚迪", "group_name": "新能源", "note": "跟踪销量"},
        )
        assert create_response.status_code == 201
        created = create_response.json()
        assert created["user_id"] == "mock-user"
        assert created["symbol"] == "002594.SZ"
        assert created["group_name"] == "新能源"
        assert created["note"] == "跟踪销量"
        assert created["stock"]["name"] == "比亚迪"
        assert created["market_data"]["symbol"] == "002594.SZ"
        assert created["market_data"]["price"] == 238.5
        assert created["risk_label"] == "待评估"

        duplicate_response = client.post(
            "/api/watchlist",
            json={"symbol": "002594.SZ", "group_name": "默认"},
        )
        assert duplicate_response.status_code == 409
        assert duplicate_response.json()["error"]["code"] == "WATCHLIST_ITEM_EXISTS"

        list_response = client.get("/api/watchlist")
        assert list_response.status_code == 200
        payload = list_response.json()
        assert len(payload) == 1
        assert payload[0]["symbol"] == "002594.SZ"
        assert payload[0]["market_data"]["change_percent"] == 1.36

        delete_response = client.delete("/api/watchlist/002594")
        assert delete_response.status_code == 204
        assert client.get("/api/watchlist").json() == []

        missing_delete_response = client.delete("/api/watchlist/002594")
        assert missing_delete_response.status_code == 404
        assert missing_delete_response.json()["error"]["code"] == "WATCHLIST_ITEM_NOT_FOUND"

        blank_response = client.post(
            "/api/watchlist",
            json={"symbol": "   ", "group_name": "默认"},
        )
        assert blank_response.status_code == 422
        assert blank_response.json()["error"]["code"] == "VALIDATION_ERROR"
    finally:
        app.dependency_overrides.clear()
