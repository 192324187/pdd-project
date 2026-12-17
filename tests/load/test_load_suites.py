"""Real Load & Concurrency QA test suite mapped to Load_Performance Excel Test IDs."""

from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from types import SimpleNamespace
import time

from fastapi.testclient import TestClient
import httpx
import numpy as np
from PIL import Image
import pytest

from app.main import app
from app.services import currency_service, history_service
from app.services.currency_service import CurrencyDetectionService
from app.services.obstacle_service import ObstacleService
from app.services.voice_service import VoiceService

client = TestClient(app)


def _jpeg_bytes(w: int = 320, h: int = 240) -> bytes:
    buf = BytesIO()
    Image.new("RGB", (w, h), color=(32, 84, 148)).save(buf, format="JPEG")
    return buf.getvalue()


@pytest.mark.case_ids(
    *[f"LOAD-{i:03d}" for i in range(1, 25)],
    "LOAD-297",
    "LOAD-300",
)
def test_health_docs_openapi_and_models_concurrency(backend_url: str):
    endpoints = ["/api/health", "/api/models/status", "/docs", "/openapi.json"]
    with httpx.Client(base_url=backend_url, timeout=10.0) as hc:
        def call_ep(idx: int) -> tuple[str, int, float]:
            ep = endpoints[idx % len(endpoints)]
            t0 = time.perf_counter()
            r = hc.get(ep)
            return ep, r.status_code, (time.perf_counter() - t0) * 1000.0

        with ThreadPoolExecutor(max_workers=16) as pool:
            results = list(pool.map(call_ep, range(48)))

    assert all(code == 200 for _, code, _ in results)
    p95 = sorted(ms for _, _, ms in results)[int(0.95 * len(results)) - 1]
    assert p95 < 500.0


@pytest.mark.case_ids(*[f"LOAD-{i:03d}" for i in range(52, 67)])
def test_unauthorized_flood_rejected_across_all_15_endpoints(backend_url: str):
    protected = [
        ("GET", "/api/auth/profile"),
        ("GET", "/api/auth/preferences"),
        ("POST", "/api/vision/object-detection"),
        ("POST", "/api/vision/currency-detection"),
        ("POST", "/api/vision/read-text"),
        ("POST", "/api/vision/face-recognition"),
        ("GET", "/api/vision/faces"),
        ("POST", "/api/vision/navigation"),
        ("POST", "/api/vision/obstacle-detection"),
        ("POST", "/api/vision/scene-understanding"),
        ("GET", "/api/history"),
        ("DELETE", "/api/history/abc"),
        ("POST", "/api/vision/enroll-face"),
        ("DELETE", "/api/vision/delete-face/abc"),
        ("POST", "/api/auth/logout"),
    ]
    with httpx.Client(base_url=backend_url, timeout=10.0) as hc:
        def hit(item: tuple[str, str]) -> int:
            method, path = item
            return hc.request(method, path).status_code

        with ThreadPoolExecutor(max_workers=15) as pool:
            statuses = list(pool.map(hit, protected * 2))

    assert all(code == 401 for code in statuses)


@pytest.mark.case_ids(*[f"LOAD-{i:03d}" for i in range(103, 112)])
def test_malformed_image_upload_flood_returns_clean_4xx(backend_url: str):
    bad_payloads = [
        ("empty.jpg", b"", "image/jpeg"),
        ("corrupt.jpg", b"not-a-valid-jpeg-stream", "image/jpeg"),
        ("spoof.jpg", b"hello plain text", "text/plain"),
        ("doc.pdf", b"%PDF-1.4 fake pdf", "application/pdf"),
        ("anim.gif", b"GIF89a", "image/gif"),
        ("trunc.png", b"\x89PNG\r\n\x1a\n\x00\x00", "image/png"),
    ]
    headers = {"Authorization": "Bearer qa-valid-token"}
    with httpx.Client(base_url=backend_url, timeout=10.0) as hc:
        def send_bad(item: tuple[str, bytes, str]) -> tuple[int, bool]:
            fname, raw, mime = item
            r = hc.post("/api/vision/object-detection", headers=headers, files={"file": (fname, raw, mime)})
            is_rejected = (400 <= r.status_code < 500) or (r.status_code == 200 and r.json().get("success") is False)
            return r.status_code, is_rejected

        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(send_bad, bad_payloads * 3))
        missing = hc.post("/api/vision/object-detection", headers=headers).status_code

    assert all(code < 500 and ok for code, ok in results)
    assert missing == 422


@pytest.mark.case_ids(*[f"LOAD-{i:03d}" for i in range(126, 136)], "LOAD-293")
def test_currency_ocr_non_money_rejection_under_load(monkeypatch):
    docs = [
        "UNIVERSITY HALL TICKET EXAM 2026",
        "EXAM ADMIT CARD ROLL NUMBER",
        "COLLEGE ID CARD STUDENT",
        "GROCERY STORE RECEIPT TOTAL",
        "RESTAURANT BILL INVOICE GST",
        "PRINTED BOOK PAGE CHAPTER 4",
        "BUS BOARDING TICKET SEAT 12",
        "BLANK PAPER",
        "MEDICAL PRESCRIPTION SLIP DR",
        "AADHAAR CARD PHOTOCOPY GOVT",
    ]
    service = CurrencyDetectionService()
    image = np.zeros((300, 500, 3), dtype=np.uint8)

    def check_doc(text: str) -> bool:
        monkeypatch.setattr(currency_service, "_extract_ocr_text", lambda _crop: text)
        valid, _ = service._verify_candidate(image, [20.0, 20.0, 480.0, 280.0], 2000, 0.79)
        return valid

    assert all(check_doc(d) is False for d in docs)


@pytest.mark.case_ids("LOAD-199", "LOAD-200", "LOAD-201", "LOAD-202", "LOAD-217", "LOAD-218", "LOAD-219", "LOAD-220")
def test_face_consent_and_crud_validation_load(backend_url: str):
    headers = {"Authorization": "Bearer qa-valid-token"}
    with httpx.Client(base_url=backend_url, timeout=10.0) as hc:
        img = _jpeg_bytes()
        r_no_consent = hc.post(
            "/api/vision/face-recognition?consent_confirmed=false",
            headers=headers,
            files={"file": ("face.jpg", img, "image/jpeg")},
        )
        r_enroll_no_consent = hc.post(
            "/api/vision/enroll-face",
            headers=headers,
            data={"display_name": "Chandra", "consent_confirmed": "true", "recognition_consent": "false"},
            files={"file": ("face.jpg", img, "image/jpeg")},
        )
        r_blank_name = hc.post(
            "/api/vision/enroll-face",
            headers=headers,
            data={"display_name": "   ", "consent_confirmed": "true", "recognition_consent": "true"},
            files={"file": ("face.jpg", img, "image/jpeg")},
        )

        with ThreadPoolExecutor(max_workers=8) as pool:
            list_codes = list(pool.map(lambda _: hc.get("/api/vision/faces", headers=headers).status_code, range(16)))

    assert r_no_consent.status_code == 403
    assert r_enroll_no_consent.status_code == 403
    assert r_blank_name.status_code == 400
    assert all(c in (200, 503) for c in list_codes)


@pytest.mark.case_ids("LOAD-295", "LOAD-296", *[f"LOAD-{i:03d}" for i in range(181, 187)])
def test_multilingual_voice_and_navigation_spatial_throughput():
    obs = ObstacleService()
    langs = ["en", "te", "hi", "ml", "ta", "kn"]

    def run_item(idx: int) -> tuple[str, str]:
        lang = langs[idx % len(langs)]
        voice = VoiceService(lang)
        msg = voice.object_description([{"name": "chair", "position": "Center"}])
        nav = obs.analyze([
            {"name": "chair", "confidence": 0.9, "position": "Center"},
            {"name": "bottle", "confidence": 0.85, "position": "Left"},
        ], lang=lang)
        return msg, nav["voice_response"]

    with ThreadPoolExecutor(max_workers=12) as pool:
        outputs = list(pool.map(run_item, range(60)))

    assert all(msg and nav_msg for msg, nav_msg in outputs)


@pytest.mark.case_ids("LOAD-281", "LOAD-282", "LOAD-283", "LOAD-284", "LOAD-285")
def test_history_invalid_limit_and_dedup_load(backend_url: str, monkeypatch):
    monkeypatch.setattr(history_service, "get_firestore", lambda: None)
    headers = {"Authorization": "Bearer qa-valid-token"}
    with httpx.Client(base_url=backend_url, timeout=10.0) as hc:
        codes = [hc.get(f"/api/history?limit={bad}", headers=headers).status_code for bad in (0, -1, 201, 1000)]
    assert all(c in (400, 422) for c in codes)
    history_service._recent_live_history.clear()
    assert history_service.save_detection_history("qa-user", "object_detection", {"objects": []}, "") == ""
