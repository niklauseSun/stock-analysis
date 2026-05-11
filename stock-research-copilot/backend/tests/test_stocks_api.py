from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_search_stock_by_chinese_name() -> None:
    response = client.get("/api/stocks/search", params={"keyword": "比亚迪"})

    assert response.status_code == 200
    assert response.json() == {
        "symbol": "002594.SZ",
        "name": "比亚迪",
        "market": "CN",
        "exchange": "SZSE",
        "currency": "CNY",
    }


def test_search_stock_by_plain_cn_symbol() -> None:
    response = client.get("/api/stocks/search", params={"keyword": "002594"})

    assert response.status_code == 200
    assert response.json()["symbol"] == "002594.SZ"


def test_search_stock_by_us_symbol() -> None:
    response = client.get("/api/stocks/search", params={"keyword": "NVDA"})

    assert response.status_code == 200
    assert response.json()["symbol"] == "NVDA"


def test_search_stock_not_found_returns_clear_error() -> None:
    response = client.get("/api/stocks/search", params={"keyword": "不存在的股票"})

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "STOCK_NOT_FOUND"


def test_analyze_rejects_blank_query_after_trim() -> None:
    response = client.post(
        "/api/stocks/analyze",
        json={"query": "   ", "market": "CN", "report_type": "summary"},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert "input" not in str(response.json()["error"]["details"])
