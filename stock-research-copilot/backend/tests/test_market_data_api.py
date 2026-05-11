from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_market_data_api_returns_mock_data_for_plain_symbol() -> None:
    response = client.get("/api/stocks/002594/market-data")

    assert response.status_code == 200
    assert response.json() == {
        "symbol": "002594.SZ",
        "price": 238.5,
        "change": 3.2,
        "change_percent": 1.36,
        "open": 235.1,
        "high": 240.2,
        "low": 233.8,
        "volume": 12000000,
        "turnover": 2860000000,
        "market_cap": 690000000000,
        "pe": 24.5,
        "pb": 4.2,
        "industry": "汽车整车",
        "source": "Mock Market Data",
        "as_of": "2026-05-09T15:00:00+08:00",
    }


def test_market_data_api_returns_mock_data_for_us_symbol() -> None:
    response = client.get("/api/stocks/NVDA/market-data")

    assert response.status_code == 200
    assert response.json()["symbol"] == "NVDA"
    assert response.json()["industry"] == "Semiconductors"


def test_market_data_api_returns_clear_error_for_unknown_symbol() -> None:
    response = client.get("/api/stocks/UNKNOWN/market-data")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "STOCK_NOT_FOUND"
