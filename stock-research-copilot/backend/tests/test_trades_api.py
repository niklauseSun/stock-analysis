from collections.abc import Generator

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.session import get_db
from app.main import app
from app.models import Base, TradeRecord


def test_trade_record_crud_and_review_flow() -> None:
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
        buy_response = client.post(
            "/api/trades",
            json={
                "symbol": "002594",
                "name": "比亚迪",
                "side": "buy",
                "price": 200,
                "quantity": 100,
                "fee": 5,
                "traded_at": "2026-01-02T10:00:00+08:00",
                "note": "首次建仓",
            },
        )
        assert buy_response.status_code == 201
        assert buy_response.json()["symbol"] == "002594.SZ"
        assert buy_response.json()["name"] == "比亚迪"

        sell_response = client.post(
            "/api/trades",
            json={
                "symbol": "002594.SZ",
                "name": "比亚迪",
                "side": "sell",
                "price": 230,
                "quantity": 50,
                "fee": 5,
                "traded_at": "2026-02-01T10:00:00+08:00",
                "note": "部分卖出",
            },
        )
        assert sell_response.status_code == 201

        list_response = client.get("/api/trades")
        assert list_response.status_code == 200
        assert [item["side"] for item in list_response.json()] == ["sell", "buy"]

        review_response = client.get("/api/trades/review")
        assert review_response.status_code == 200
        payload = review_response.json()
        assert payload["metrics"]["total_trades"] == 2
        assert payload["metrics"]["total_invested"] == 20005
        assert payload["metrics"]["realized_pnl"] == 1492.5
        assert payload["metrics"]["win_rate"] == 1.0
        assert payload["metrics"]["average_holding_days"] == 30.0
        assert payload["metrics"]["frequent_trading"]["detected"] is False
        assert payload["metrics"]["chase_up_sell_down"]["status"] == "placeholder"
        assert "## 整体交易表现" in payload["ai_report"]["content"]
        assert "## 风险提示" in payload["ai_report"]["content"]
        assert "应该买哪只股票" not in payload["ai_report"]["content"]
        assert "不构成任何投资建议" in payload["ai_report"]["content"]
    finally:
        app.dependency_overrides.clear()


def test_trade_csv_import_success_and_validation_error() -> None:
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
        csv_content = "\n".join(
            [
                "symbol,name,side,price,quantity,fee,traded_at,note",
                "NVDA,英伟达,buy,100,10,1,2026-01-01T09:30:00-05:00,观察AI算力",
                "NVDA,英伟达,sell,120,10,1,2026-01-20T09:30:00-05:00,阶段复盘",
            ]
        )
        import_response = client.post("/api/trades/import", json={"csv_content": csv_content})
        assert import_response.status_code == 201
        assert import_response.json()["imported_count"] == 2

        with session_factory() as session:
            records = session.scalars(select(TradeRecord)).all()

        assert len(records) == 2
        assert records[0].symbol == "NVDA"

        invalid_response = client.post(
            "/api/trades/import",
            json={
                "csv_content": "\n".join(
                    [
                        "symbol,name,side,price,quantity,fee,traded_at,note",
                        "NVDA,英伟达,hold,abc,10,1,2026-01-01T09:30:00-05:00,错误行",
                    ]
                )
            },
        )
        assert invalid_response.status_code == 422
        assert invalid_response.json()["error"]["code"] == "TRADE_CSV_VALIDATION_ERROR"
        assert invalid_response.json()["error"]["details"]["errors"][0]["row"] == 2
    finally:
        app.dependency_overrides.clear()


def test_trade_csv_import_accepts_raw_text_csv_body() -> None:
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
        response = client.post(
            "/api/trades/import",
            content=(
                "symbol,name,side,price,quantity,fee,traded_at,note\n"
                "0700.HK,腾讯控股,buy,400,100,10,2026-03-01T10:00:00+08:00,CSV原文"
            ),
            headers={"Content-Type": "text/csv"},
        )

        assert response.status_code == 201
        assert response.json()["records"][0]["symbol"] == "0700.HK"
    finally:
        app.dependency_overrides.clear()
