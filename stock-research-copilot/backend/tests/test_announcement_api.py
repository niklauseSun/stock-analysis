from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_announcement_api_returns_mock_announcements_for_plain_symbol() -> None:
    response = client.get("/api/stocks/002594/announcements")

    assert response.status_code == 200
    body = response.json()
    assert body[0] == {
        "title": "2025年年度报告",
        "type": "财报",
        "published_at": "2026-04-28T18:00:00+08:00",
        "url": "https://example.com/announcement/byd-annual",
        "summary": "比亚迪发布2025年年度报告，披露经营情况与财务数据。",
        "source": "Mock Announcement",
        "is_important": True,
    }


def test_announcement_api_supports_lookback_days_query() -> None:
    response = client.get("/api/stocks/002594/announcements", params={"lookback_days": 30})

    assert response.status_code == 200
    assert all("2026-" in item["published_at"] for item in response.json())


def test_announcement_api_rejects_invalid_lookback_days() -> None:
    response = client.get("/api/stocks/002594/announcements", params={"lookback_days": 7})

    assert response.status_code == 422


def test_announcement_api_returns_clear_error_for_unknown_symbol() -> None:
    response = client.get("/api/stocks/UNKNOWN/announcements")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "STOCK_NOT_FOUND"
