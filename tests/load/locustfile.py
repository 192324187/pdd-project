"""Locust load-test scenario for AI Smart Vision FastAPI endpoints."""

from io import BytesIO
from locust import HttpUser, between, task
from PIL import Image


def _sample_jpeg_bytes() -> bytes:
    buf = BytesIO()
    Image.new("RGB", (640, 480), color=(40, 90, 140)).save(buf, format="JPEG")
    return buf.getvalue()


class SmartVisionUser(HttpUser):
    wait_time = between(0.2, 0.8)

    def on_start(self) -> None:
        self.jpeg = _sample_jpeg_bytes()
        self.headers = {"Authorization": "Bearer qa-valid-token"}

    @task(4)
    def health(self) -> None:
        self.client.get("/api/health")

    @task(3)
    def models_status(self) -> None:
        self.client.get("/api/models/status")

    @task(2)
    def unauthorized_guard(self) -> None:
        with self.client.post("/api/vision/object-detection", catch_response=True) as resp:
            if resp.status_code == 401:
                resp.success()
            else:
                resp.failure(f"Expected 401, got {resp.status_code}")

    @task(2)
    def history_invalid_limit_guard(self) -> None:
        with self.client.get("/api/history?limit=999", headers=self.headers, catch_response=True) as resp:
            if resp.status_code in (400, 401, 503):
                resp.success()
            else:
                resp.failure(f"Unexpected status {resp.status_code}")
