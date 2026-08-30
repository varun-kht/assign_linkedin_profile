from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_healthz():
    resp = client.get("/healthz")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_get_profile_success():
    resp = client.get("/api/v1/profile", params={"url": "https://www.linkedin.com/in/williamhgates"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["name"] == "Bill Gates"
    assert body["public_identifier"] == "williamhgates"
    assert body["source"] in ("mock", "cache")


def test_get_profile_invalid_url_returns_400():
    resp = client.get("/api/v1/profile", params={"url": "https://example.com/in/foo"})
    assert resp.status_code == 400
    assert "detail" in resp.json()


def test_get_profile_not_found_returns_404():
    resp = client.get("/api/v1/profile", params={"url": "https://linkedin.com/in/does-not-exist"})
    assert resp.status_code == 404


def test_get_profile_missing_url_param_returns_422():
    resp = client.get("/api/v1/profile")
    assert resp.status_code == 422


def test_cache_then_refresh():
    params = {"url": "https://www.linkedin.com/in/satyanadella"}
    first = client.get("/api/v1/profile", params=params)
    second = client.get("/api/v1/profile", params=params)
    assert second.json()["source"] == "cache"

    refreshed = client.get("/api/v1/profile", params={**params, "refresh": "true"})
    assert refreshed.json()["source"] == "mock"
