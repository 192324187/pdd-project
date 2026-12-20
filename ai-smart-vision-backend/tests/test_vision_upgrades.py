from types import SimpleNamespace

import numpy as np
import pytest

from app.api import currency_detection, face_recognition, object_detection, scene_understanding
from app.services import currency_service
from app.services.currency_service import CurrencyDetectionService
from app.services.face_service import FaceRecognitionService
from app.services.navigation_service import NavigationService
from app.services.object_service import _classify_clothing_color


@pytest.mark.asyncio
async def test_face_recognition_returns_no_face_message_when_none_detected(monkeypatch):
    async def decode_image(_file):
        return np.zeros((240, 320, 3), dtype=np.uint8), b"img"

    svc = FaceRecognitionService()
    monkeypatch.setattr(svc, "_detect_faces", lambda img: (img, None))
    monkeypatch.setattr(face_recognition, "validate_and_decode_image", decode_image)
    monkeypatch.setattr(face_recognition, "_face", svc)

    res = await face_recognition.face_recognition(file=None, consent_confirmed=True, lang="en", user={"uid": "u1"})
    assert res["success"] is True
    assert res["data"]["status"] == "No Face"
    assert res["data"]["identity"] == "No Face Detected"
    assert res["voice_response"] == "No face detected. Check again."


@pytest.mark.asyncio
async def test_object_detection_includes_measurements_and_laptop_screen_content(monkeypatch):
    async def decode_image(_file):
        return np.zeros((720, 1280, 3), dtype=np.uint8), b"img"

    monkeypatch.setattr(object_detection, "validate_and_decode_image", decode_image)
    monkeypatch.setattr(
        object_detection._object_service,
        "detect",
        lambda _img: [
            {
                "name": "laptop",
                "confidence": 0.91,
                "position": "Center",
                "box": [100, 80, 900, 620],
                "width_px": 800,
                "height_px": 540,
                "frame_width": 1280,
                "frame_height": 720,
                "coverage_pct": 46.9,
            }
        ],
    )
    monkeypatch.setattr(object_detection, "_read_object_screen_text", lambda _img, _obj: "VS Code Python Main App")

    res = await object_detection.object_detection(file=None, user={"uid": "u1"}, record_history=False, enhanced=False, lang="en")
    assert res["success"] is True
    obj = res["data"]["objects"][0]
    assert obj["width_px"] == 800
    assert obj["height_px"] == 540
    assert obj["coverage_pct"] == 46.9
    assert obj["screen_text"] == "VS Code Python Main App"
    assert "800 by 540 pixels" in res["voice_response"]
    assert "VS Code Python Main App" in res["voice_response"]


def test_international_currency_ocr_identifies_foreign_money_and_rejects_documents(monkeypatch):
    service = CurrencyDetectionService()
    monkeypatch.setattr(currency_service, "_extract_ocr_text", lambda _crop: "FEDERAL RESERVE NOTE UNITED STATES OF AMERICA 20 DOLLARS")
    matched = service.detect_international_ocr(np.zeros((200, 400, 3), dtype=np.uint8), lang="en")
    assert matched is not None
    data, voice = matched
    assert data["currency"] == "USD"
    assert data["country"] == "United States"
    assert data["denomination"] == 20
    assert "US Dollar" in voice and "United States" in voice

    monkeypatch.setattr(currency_service, "_extract_ocr_text", lambda _crop: "UNIVERSITY HALL TICKET EXAM 20 DOLLARS")
    rejected = service.detect_international_ocr(np.zeros((200, 400, 3), dtype=np.uint8), lang="en")
    assert rejected is None


@pytest.mark.asyncio
async def test_currency_endpoint_uses_gemini_global_fallback_for_foreign_currency(monkeypatch):
    async def decode_image(_file):
        return np.zeros((200, 400, 3), dtype=np.uint8), b"img"

    monkeypatch.setattr(currency_detection, "validate_and_decode_image", decode_image)
    monkeypatch.setattr(
        currency_detection._currency,
        "detect",
        lambda _img: ({"currency": "INR", "denomination": None, "status": "Not Money", "confidence": None}, "Not money."),
    )
    monkeypatch.setattr(currency_detection._currency, "detect_international_ocr", lambda _img, lang="en": None)
    monkeypatch.setattr(currency_detection, "get_settings", lambda: SimpleNamespace(google_gemini_api_key="test-key"))
    monkeypatch.setattr(
        currency_detection._gemini,
        "identify_currency",
        lambda *_args, **_kwargs: {
            "is_money": True,
            "amount": 50,
            "currency_code": "EUR",
            "currency_name": "Euro",
            "country": "Eurozone",
            "voice_message": "This is a 50 Euro note from the Eurozone.",
        },
    )

    fake_file = SimpleNamespace(content_type="image/jpeg")
    res = await currency_detection.currency_detection(file=fake_file, user={"uid": "u1"}, record_history=False, lang="en")
    assert res["success"] is True
    assert res["data"]["denomination"] == 50
    assert res["data"]["currency"] == "EUR"
    assert res["data"]["country"] == "Eurozone"
    assert "50 Euro" in res["voice_response"]


def test_navigation_service_names_real_obstacles_and_clear_direction():
    svc = NavigationService()
    out = svc.analyze(
        [{"name": "dining table", "position": "Center", "coverage_pct": 30.0}],
        lang="en",
    )
    assert out["center_obstacles"] == 1
    assert "dining table" in out["guidance"].lower()
    assert "right" in out["guidance"].lower()


@pytest.mark.asyncio
async def test_face_recognition_announces_expression_and_action(monkeypatch):
    async def decode_image(_file):
        return np.zeros((240, 320, 3), dtype=np.uint8), b"img"

    svc = FaceRecognitionService()
    monkeypatch.setattr(
        svc,
        "recognize",
        lambda _uid, _img: {
            "identity": "Ramesh",
            "status": "Known Person",
            "match_distance": 0.25,
            "face_id": "f1",
            "faces_detected": 1,
            "matched_names": ["Ramesh"],
            "expression": "neutral",
        },
    )
    monkeypatch.setattr(face_recognition, "validate_and_decode_image", decode_image)
    monkeypatch.setattr(face_recognition, "_face", svc)
    monkeypatch.setattr(face_recognition, "get_settings", lambda: SimpleNamespace(google_gemini_api_key="test-key"))
    monkeypatch.setattr(
        face_recognition._gemini,
        "analyze_face_expression",
        lambda *_args, **_kwargs: {
            "expression": "crying",
            "body_action": "sitting and wiping eyes",
            "spoken_phrase": "The face is crying while sitting down.",
            "action_hint": "Ask gently if they need comfort or help.",
        },
    )

    fake_file = SimpleNamespace(content_type="image/jpeg")
    res = await face_recognition.face_recognition(file=fake_file, consent_confirmed=True, lang="en", user={"uid": "u1"})
    assert res["success"] is True
    assert res["data"]["expression"] == "crying"
    assert res["data"]["body_action"] == "sitting and wiping eyes"
    assert "comfort" in res["data"]["action_guidance"].lower()
    assert "crying" in res["voice_response"].lower()
    assert "Ramesh" in res["voice_response"]


@pytest.mark.asyncio
async def test_ask_gemini_endpoint_answers_text_and_image_queries(monkeypatch):
    monkeypatch.setattr(
        scene_understanding._scene,
        "ask_question",
        lambda q, context="general", content=None, mime_type=None, lang="en": f"[{context}] Answered: {q} (img={bool(content)})",
    )
    res_text = await scene_understanding.ask_gemini(
        question="What brand is this laptop?",
        context="object recognition",
        lang="en",
        file=None,
        user={"uid": "u1"},
    )
    assert res_text["success"] is True
    assert "object recognition" in res_text["voice_response"]
    assert "img=False" in res_text["voice_response"]


def test_clothing_color_classifier_detects_dark_and_bright_colors():
    black_crop = np.full((20, 20, 3), 20, dtype=np.uint8)
    blue_crop = np.zeros((20, 20, 3), dtype=np.uint8)
    blue_crop[:, :, 0] = 220  # BGR blue
    assert _classify_clothing_color(black_crop) == "black"
    assert _classify_clothing_color(blue_crop) == "blue"
