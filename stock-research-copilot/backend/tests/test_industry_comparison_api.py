from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_industry_comparison_api_returns_mock_peer_comparison() -> None:
    response = client.get("/api/stocks/002594/industry-comparison")

    assert response.status_code == 200
    payload = response.json()
    assert payload["stock"]["symbol"] == "002594.SZ"
    assert payload["industry"] == "汽车整车"
    assert payload["comparison"][0]["is_target"] is True
    assert payload["comparison"][0]["metrics"]["market_cap"] == 690000000000
    assert payload["comparison"][0]["metrics"]["revenue"] == 424061000000
    assert payload["comparison"][0]["metrics"]["return_1m"] == 3.8
    assert any(item["metrics"]["net_profit"] is None for item in payload["comparison"])
    assert payload["ai_summary"]["format"] == "markdown"
    assert "## 行业对比摘要" in payload["ai_summary"]["content"]
    assert "不构成任何投资建议" in payload["ai_summary"]["content"]
    assert payload["compliance_result"]["risk_level"] == "low"


def test_industry_comparison_api_returns_clear_error_for_unknown_symbol() -> None:
    response = client.get("/api/stocks/UNKNOWN/industry-comparison")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "STOCK_NOT_FOUND"
