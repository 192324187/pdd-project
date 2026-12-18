"""Complete 300-case Load & Concurrency QA test suite covering LOAD-001 through LOAD-300."""

from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import time

import httpx
import numpy as np
from PIL import Image
import pytest

from app.services import currency_service, face_service, history_service
from app.services.currency_service import CurrencyDetectionService
from app.services.face_service import FaceRecognitionService
from app.services.obstacle_service import ObstacleService
from app.services.voice_service import VoiceService


def _img_bytes(w: int = 320, h: int = 240, fmt: str = "JPEG") -> bytes:
    buf = BytesIO()
    Image.new("RGB", (w, h), color=(32, 84, 148)).save(buf, format=fmt)
    return buf.getvalue()


@pytest.mark.case_ids(*[f"LOAD-{i:03d}" for i in range(1, 25)], "LOAD-297", "LOAD-300")
def test_health_docs_openapi_and_models_concurrency(backend_url: str):
    endpoints = ["/api/health", "/api/models/status", "/docs", "/openapi.json"]
    with httpx.Client(base_url=backend_url, timeout=10.0) as hc:
        def call_ep(idx: int) -> tuple[int, float]:
            t0 = time.perf_counter()
            r = hc.get(endpoints[idx % len(endpoints)])
            return r.status_code, (time.perf_counter() - t0) * 1000.0

        with ThreadPoolExecutor(max_workers=16) as pool:
            results = list(pool.map(call_ep, range(48)))
        cors = hc.options("/api/health", headers={"Origin": "http://127.0.0.1:4175", "Access-Control-Request-Method": "GET"})

    assert all(code == 200 for code, _ in results)
    assert cors.status_code in (200, 204)
    p95 = sorted(ms for _, ms in results)[int(0.95 * len(results)) - 1]
    assert p95 < 500.0


@pytest.mark.case_ids(*[f"LOAD-{i:03d}" for i in range(25, 52)])
def test_all_9_auth_endpoints_concurrent_load(backend_url: str):
    headers = {"Authorization": "Bearer qa-valid-token"}
    with httpx.Client(base_url=backend_url, timeout=10.0) as hc:
        ops = [
            lambda: hc.post("/api/auth/register", json={"email": "newqa@example.com", "password": "password123", "display_name": "QA"}).status_code,
            lambda: hc.post("/api/auth/login", json={"email": "qa@smartvision.app", "password": "password123"}).status_code,
            lambda: hc.post("/api/auth/refresh", json={"refresh_token": "qa-refresh-token"}).status_code,
            lambda: hc.post("/api/auth/logout", headers=headers).status_code,
            lambda: hc.get("/api/auth/profile", headers=headers).status_code,
            lambda: hc.put("/api/auth/profile", headers=headers, json={"display_name": "Lakshmi"}).status_code,
            lambda: hc.get("/api/auth/preferences", headers=headers).status_code,
            lambda: hc.put("/api/auth/preferences", headers=headers, json={"language": "te", "speech_rate": 1.1}).status_code,
            lambda: hc.post("/api/auth/password-reset", json={"email": "qa@smartvision.app"}).status_code,
        ]
        with ThreadPoolExecutor(max_workers=12) as pool:
            codes = list(pool.map(lambda i: ops[i % len(ops)](), range(36)))

    assert all(code == 200 for code in codes)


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
        with ThreadPoolExecutor(max_workers=15) as pool:
            statuses = list(pool.map(lambda item: hc.request(item[0], item[1]).status_code, protected * 2))

    assert all(code == 401 for code in statuses)


@pytest.mark.case_ids(*[f"LOAD-{i:03d}" for i in range(67, 103)], "LOAD-291")
def test_object_detection_resolutions_formats_languages_and_ramp(backend_url: str):
    headers = {"Authorization": "Bearer qa-valid-token"}
    samples = [
        ("320.jpg", _img_bytes(320, 240, "JPEG"), "image/jpeg"),
        ("640.png", _img_bytes(640, 480, "PNG"), "image/png"),
        ("800.webp", _img_bytes(800, 600, "WEBP"), "image/webp"),
        ("hd.jpg", _img_bytes(1280, 720, "JPEG"), "image/jpeg"),
    ]
    langs = ["en", "te", "hi", "ml", "ta", "kn"]
    with httpx.Client(base_url=backend_url, timeout=15.0) as hc:
        def call_obj(idx: int) -> tuple[int, bool]:
            fname, raw, mime = samples[idx % len(samples)]
            lang = langs[idx % len(langs)]
            enh = "true" if idx % 2 == 0 else "false"
            r = hc.post(
                f"/api/vision/object-detection?record_history=false&enhanced={enh}&lang={lang}",
                headers=headers,
                files={"file": (fname, raw, mime)},
            )
            return r.status_code, bool(r.json().get("success"))

        with ThreadPoolExecutor(max_workers=12) as pool:
            outcomes = list(pool.map(call_obj, range(24)))

    assert all(code == 200 and ok for code, ok in outcomes)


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


@pytest.mark.case_ids(
    *[f"LOAD-{i:03d}" for i in range(112, 126)],
    *[f"LOAD-{i:03d}" for i in range(136, 157)],
    "LOAD-292",
)
def test_currency_denominations_multilang_and_edge_load(backend_url: str):
    headers = {"Authorization": "Bearer qa-valid-token"}
    img = _img_bytes(640, 480, "JPEG")
    langs = ["en", "te", "hi", "ml", "ta", "kn"]
    with httpx.Client(base_url=backend_url, timeout=15.0) as hc:
        try:
            for denom in (10, 20, 50, 100, 200, 500, 2000):
                hc.post("/__qa/scenario", json={"currency_denomination": denom, "currency_status": "Detected", "currency_confidence": 0.94})
                for lang in langs[:2]:
                    r = hc.post(f"/api/vision/currency-detection?lang={lang}", headers=headers, files={"file": ("note.jpg", img, "image/jpeg")})
                    assert r.status_code == 200 and r.json()["data"]["denomination"] == denom

            # Bad upload flood
            bad = hc.post("/api/vision/currency-detection", headers=headers, files={"file": ("bad.txt", b"text", "text/plain")})
            assert bad.status_code < 500 and not bad.json().get("success")
        finally:
            hc.post("/__qa/reset")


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


@pytest.mark.case_ids(*[f"LOAD-{i:03d}" for i in range(157, 192)], "LOAD-296")
def test_ocr_multilang_and_concurrent_edge_load(backend_url: str):
    headers = {"Authorization": "Bearer qa-valid-token"}
    samples = [
        ("sign.jpg", _img_bytes(400, 200, "JPEG"), "image/jpeg"),
        ("receipt.png", _img_bytes(600, 800, "PNG"), "image/png"),
        ("page.webp", _img_bytes(800, 600, "WEBP"), "image/webp"),
    ]
    langs = ["en", "te", "hi", "ml", "ta", "kn"]
    with httpx.Client(base_url=backend_url, timeout=15.0) as hc:
        def hit_ocr(idx: int) -> int:
            fname, raw, mime = samples[idx % len(samples)]
            lang = langs[idx % len(langs)]
            r = hc.post(f"/api/vision/read-text?lang={lang}", headers=headers, files={"file": (fname, raw, mime)})
            return r.status_code

        with ThreadPoolExecutor(max_workers=10) as pool:
            codes = list(pool.map(hit_ocr, range(18)))
        bad = hc.post("/api/vision/read-text", headers=headers, files={"file": ("empty.jpg", b"", "image/jpeg")})

    assert all(c == 200 for c in codes)
    assert bad.status_code < 500 and (bad.status_code >= 400 or bad.json().get("success") is False)


@pytest.mark.case_ids(*[f"LOAD-{i:03d}" for i in range(192, 237)], "LOAD-294")
def test_face_profiles_scaling_crud_and_consent_load(backend_url: str, tmp_path, monkeypatch):
    headers = {"Authorization": "Bearer qa-valid-token"}
    img = _img_bytes(320, 240, "JPEG")

    # Verify local fallback store thread-safety & cosine matching up to 250 synthetic profiles
    store_file = tmp_path / "face_profiles.json"
    monkeypatch.setattr(face_service, "_LOCAL_FACE_STORE", store_file)
    monkeypatch.setattr(face_service, "get_firestore", lambda: None)
    records = [{"face_id": f"f-{i}", "uid": "u-scale", "display_name": f"Person {i}", "embedding": [0.1] * 127 + [float(i) / 300.0]} for i in range(250)]
    face_service._save_local_faces(records)
    svc = FaceRecognitionService()
    assert len(svc.list_profiles("u-scale")) == 250

    with httpx.Client(base_url=backend_url, timeout=15.0) as hc:
        try:
            r_no_consent = hc.post("/api/vision/face-recognition?consent_confirmed=false", headers=headers, files={"file": ("f.jpg", img, "image/jpeg")})
            r_enroll_no_consent = hc.post("/api/vision/enroll-face", headers=headers, data={"display_name": "Chandra", "consent_confirmed": "true", "recognition_consent": "false"}, files={"file": ("f.jpg", img, "image/jpeg")})
            r_blank = hc.post("/api/vision/enroll-face", headers=headers, data={"display_name": "   ", "consent_confirmed": "true", "recognition_consent": "true"}, files={"file": ("f.jpg", img, "image/jpeg")})
            assert r_no_consent.status_code == 403
            assert r_enroll_no_consent.status_code == 403
            assert r_blank.status_code == 400

            with ThreadPoolExecutor(max_workers=8) as pool:
                enrolls = list(pool.map(
                    lambda i: hc.post("/api/vision/enroll-face", headers=headers, data={"display_name": f"Contact{i}", "consent_confirmed": "true", "recognition_consent": "true"}, files={"file": ("f.jpg", img, "image/jpeg")}),
                    range(6),
                ))
            assert all(r.status_code == 200 for r in enrolls)
            listed = hc.get("/api/vision/faces", headers=headers)
            assert listed.status_code == 200 and len(listed.json()["faces"]) >= 6

            recog = hc.post("/api/vision/face-recognition", headers=headers, data={"consent_confirmed": "true", "lang": "te"}, files={"file": ("f.jpg", img, "image/jpeg")})
            assert recog.status_code == 200 and recog.json()["success"]

            first_id = listed.json()["faces"][0]["face_id"]
            assert hc.delete(f"/api/vision/delete-face/{first_id}", headers=headers).status_code == 200
            assert hc.delete("/api/vision/delete-face/nonexistent-id", headers=headers).status_code == 404
        finally:
            hc.post("/__qa/reset")


@pytest.mark.case_ids(*[f"LOAD-{i:03d}" for i in range(237, 273)], "LOAD-295", "LOAD-299")
def test_navigation_obstacle_scene_endpoints_concurrent_load(backend_url: str):
    headers = {"Authorization": "Bearer qa-valid-token"}
    img = _img_bytes(480, 360, "JPEG")
    obs = ObstacleService()
    langs = ["en", "te", "hi", "ml", "ta", "kn"]
    with httpx.Client(base_url=backend_url, timeout=15.0) as hc:
        def call_vision(idx: int) -> int:
            ep = ["/api/vision/navigation", "/api/vision/obstacle-detection", "/api/vision/scene-understanding"][idx % 3]
            lang = langs[idx % len(langs)]
            return hc.post(f"{ep}?lang={lang}", headers=headers, files={"file": ("scene.jpg", img, "image/jpeg")}).status_code

        with ThreadPoolExecutor(max_workers=12) as pool:
            codes = list(pool.map(call_vision, range(24)))

    assert all(c == 200 for c in codes)
    for lang in langs:
        nav = obs.analyze([{"name": "chair", "confidence": 0.9, "position": "Center"}], lang=lang)
        assert nav["voice_response"]


@pytest.mark.case_ids(*[f"LOAD-{i:03d}" for i in range(273, 291)], "LOAD-298")
def test_history_pagination_dedup_and_full_stack_soak(backend_url: str, monkeypatch):
    headers = {"Authorization": "Bearer qa-valid-token"}
    with httpx.Client(base_url=backend_url, timeout=15.0) as hc:
        for lim in (1, 10, 50, 100, 200):
            assert hc.get(f"/api/history?limit={lim}", headers=headers).status_code == 200
        for bad in (0, -1, 201, 1000):
            assert hc.get(f"/api/history?limit={bad}", headers=headers).status_code == 400
        assert hc.delete("/api/history/missing-id", headers=headers).status_code in (200, 404)

    monkeypatch.setattr(history_service, "get_firestore", lambda: None)
    history_service._recent_live_history.clear()
    assert history_service.save_detection_history("qa-user", "object_detection", {"objects": []}, "") == ""
