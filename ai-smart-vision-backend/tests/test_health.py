from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_models_status():
    response = client.get("/api/models/status")
    assert response.status_code == 200
    assert "models" in response.json()


def test_protected_endpoint_requires_auth():
    response = client.post("/api/vision/object-detection")
    assert response.status_code == 401
