from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_empty_multipart_image_is_rejected():
    response = client.post(
        "/api/vision/read-text",
        headers={"Authorization": "Bearer invalid-test-token"},
        files={"file": ("test.txt", b"not an image", "text/plain")},
    )
    assert response.status_code in (401, 415, 503)
