from collections.abc import Generator

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.session import get_db
from app.main import app
from app.models import Base, StockReport
from app.services.compliance_service import COMPLIANCE_DISCLAIMER


def test_financial_report_api_returns_markdown_and_persists_financial_report() -> None:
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
        response = client.get("/api/stocks/002594/financial-report")

        assert response.status_code == 200
        payload = response.json()
        assert payload["report_id"]
        assert payload["stock"]["symbol"] == "002594.SZ"
        assert payload["financial_data"]["revenue"] == 424061000000
        assert payload["ratios"]["rd_expense_ratio"] > 0
        assert payload["ai_report"]["format"] == "markdown"
        assert "## 财报核心结论" in payload["ai_report"]["content"]
        assert "## 风险提示" in payload["ai_report"]["content"]
        assert payload["ai_report"]["content"].endswith(COMPLIANCE_DISCLAIMER)
        assert payload["compliance_result"]["risk_level"] == "low"
        assert "买入" not in payload["ai_report"]["content"]
        assert "卖出" not in payload["ai_report"]["content"]
        assert "持有" not in payload["ai_report"]["content"]

        with session_factory() as session:
            reports = session.scalars(select(StockReport)).all()

        assert len(reports) == 1
        assert reports[0].symbol == "002594.SZ"
        assert reports[0].report_type == "financial"
        assert reports[0].ai_report["format"] == "markdown"
        assert reports[0].ai_report["financial_data"]["revenue"] == 424061000000
    finally:
        app.dependency_overrides.clear()


def test_financial_report_api_returns_clear_error_for_unknown_symbol() -> None:
    response = TestClient(app).get("/api/stocks/UNKNOWN/financial-report")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "STOCK_NOT_FOUND"
