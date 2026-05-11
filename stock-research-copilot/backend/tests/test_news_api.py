from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_news_api_returns_mock_news_for_plain_symbol() -> None:
    response = client.get("/api/stocks/002594/news")

    assert response.status_code == 200
    body = response.json()
    assert body[0] == {
        "title": "比亚迪发布新车型",
        "summary": "比亚迪发布新车型并披露智能化配置，市场关注后续销量表现。",
        "source": "Mock News",
        "published_at": "2026-05-09T10:30:00+08:00",
        "url": "https://example.com/news/byd-1",
        "keywords": ["比亚迪", "002594.SZ", "新能源车"],
        "sentiment": "neutral",
    }


def test_news_api_returns_mock_news_for_us_symbol() -> None:
    response = client.get("/api/stocks/NVDA/news")

    assert response.status_code == 200
    assert response.json()[0]["source"] == "Mock News"
    assert "NVDA" in response.json()[0]["keywords"]


def test_news_api_returns_clear_error_for_unknown_symbol() -> None:
    response = client.get("/api/stocks/UNKNOWN/news")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "STOCK_NOT_FOUND"
