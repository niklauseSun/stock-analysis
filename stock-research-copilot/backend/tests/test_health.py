from fastapi.testclient import TestClient

from app.api.v1 import health as health_module
from app.main import app

client = TestClient(app)


def test_root_health() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_api_health() -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_readyz(monkeypatch) -> None:
    monkeypatch.setattr(health_module, "_check_postgres", lambda: "ok")
    monkeypatch.setattr(health_module, "_check_redis", lambda: "ok")

    response = client.get("/api/v1/readyz")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["dependencies"] == {"postgres": "ok", "redis": "ok"}


def test_readyz_returns_503_when_dependency_is_unavailable(monkeypatch) -> None:
    monkeypatch.setattr(health_module, "_check_postgres", lambda: "ok")
    monkeypatch.setattr(health_module, "_check_redis", lambda: "error")

    response = client.get("/api/v1/readyz")

    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "error"
    assert body["dependencies"] == {"postgres": "ok", "redis": "error"}
