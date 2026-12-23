from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_endpoint():
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["app_name"] == "YUKTICORE"
    assert "toolchains" in data
    assert data["toolchains"]["python"]["available"] is True


def test_languages_endpoint():
    res = client.get("/api/v1/languages")
    assert res.status_code == 200
    langs = res.json()
    ids = {lang["id"] for lang in langs}
    assert {"python", "cpp", "cuda"}.issubset(ids)
