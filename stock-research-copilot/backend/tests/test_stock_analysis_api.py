from collections.abc import Generator
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.session import get_db
from app.main import app
from app.models import Base, QueryLog, StockReport
from app.services.compliance_service import COMPLIANCE_DISCLAIMER


def test_stock_analysis_api_returns_complete_report_and_persists_records() -> None:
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
            "/api/stocks/analyze",
            json={"query": "比亚迪", "market": "CN", "report_type": "summary"},
        )

        assert response.status_code == 200
        payload = response.json()
        assert payload["report_id"]
        assert payload["stock"]["symbol"] == "002594.SZ"
        assert payload["market_data"]["symbol"] == "002594.SZ"
        assert isinstance(payload["news"], list)
        assert isinstance(payload["announcements"], list)
        assert payload["ai_report"]["format"] == "markdown"
        assert "## 核心摘要" in payload["ai_report"]["content"]
        assert payload["ai_report"]["content"].endswith(COMPLIANCE_DISCLAIMER)
        assert payload["compliance_result"]["risk_level"] == "low"
        assert payload["created_at"]

        report_response = client.get(f"/api/reports/{payload['report_id']}")
        assert report_response.status_code == 200
        report_payload = report_response.json()
        assert report_payload["report_id"] == payload["report_id"]
        assert report_payload["stock"]["symbol"] == "002594.SZ"
        assert report_payload["ai_report"]["content"] == payload["ai_report"]["content"]

        missing_response = client.get(f"/api/reports/{uuid4()}")
        assert missing_response.status_code == 404
        assert missing_response.json()["error"]["code"] == "REPORT_NOT_FOUND"

        with session_factory() as session:
            reports = session.scalars(select(StockReport)).all()
            query_logs = session.scalars(select(QueryLog)).all()

        assert len(reports) == 1
        assert reports[0].symbol == "002594.SZ"
        assert reports[0].report_type == "summary"
        assert reports[0].ai_report["format"] == "markdown"
        assert len(query_logs) == 1
        assert query_logs[0].query == "比亚迪"
        assert query_logs[0].status == "SUCCESS"
    finally:
        app.dependency_overrides.clear()
