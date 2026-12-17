"""Standalone FastAPI QA server subprocess for deterministic Selenium, Appium, UI/UX, and Load tests."""

from __future__ import annotations

import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "ai-smart-vision-backend"

os.environ["CORS_ORIGINS"] = "*"
_yolo_dir = BACKEND_DIR / ".local_data" / "ultralytics"
_yolo_dir.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("YOLO_CONFIG_DIR", str(_yolo_dir))

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi import Depends, HTTPException, status  # noqa: E402
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer  # noqa: E402
import uvicorn  # noqa: E402

from app.api import (  # noqa: E402
    auth as auth_api,
    currency_detection,
    face_recognition,
    history as history_api,
    navigation,
    object_detection,
    obstacle_detection,
    scene_understanding,
    text_reading,
)
from app.core.config import get_settings  # noqa: E402
from app.core import firebase as firebase_mod  # noqa: E402
from app.core.security import get_current_user  # noqa: E402
import app.main as main_mod  # noqa: E402
from app.services import face_service as face_service_mod, history_service as history_service_mod  # noqa: E402

get_settings.cache_clear()
from app.main import app  # noqa: E402


class _FakeSnap:
    exists = True
    id = "qa-item"

    def to_dict(self):
        return {"display_name": "Lakshmi"}


class _FakeQuery:
    def where(self, *_a, **_kw):
        return self

    def order_by(self, *_a, **_kw):
        return self

    def limit(self, *_a, **_kw):
        return self

    def stream(self):
        return []


class _FakeDoc:
    def get(self):
        return _FakeSnap()

    def set(self, *_a, **_kw):
        return None

    def delete(self):
        return None

    def collection(self, _name):
        return _FakeCol()


class _FakeCol(_FakeQuery):
    def document(self, *_a):
        return _FakeDoc()


class _FakeDb:
    def collection(self, _name):
        return _FakeCol()


def _install_qa_stubs() -> None:
    fake_objects = [{"name": "chair", "confidence": 0.92, "position": "Center", "width_px": 120, "height_px": 140}]
    fake_db = _FakeDb()
    main_mod.init_firebase = lambda: None
    firebase_mod.init_firebase = lambda: None
    firebase_mod.get_firebase_auth = lambda: None
    firebase_mod.get_firestore = lambda: fake_db
    auth_api.get_firebase_auth = lambda: None
    auth_api.get_firestore = lambda: fake_db
    history_api.get_firestore = lambda: fake_db
    history_service_mod.get_firestore = lambda: fake_db
    face_service_mod.get_firestore = lambda: fake_db

    for svc in (object_detection._object_service, navigation._object, obstacle_detection._object):
        svc.load = lambda: None
        svc.detect = lambda _img, _objs=fake_objects: list(_objs)

    text_reading._ocr.load = lambda: None
    text_reading._ocr.read_text = lambda _img: ({"extracted_text": "SMART VISION QA"}, "The text says: SMART VISION QA")

    currency_detection._currency.load = lambda: None
    currency_detection._currency.detect = lambda _img: (
        {"currency": "INR", "denomination": None, "status": "Not Money", "confidence": None},
        "Not money. No Indian currency note was detected.",
    )

    face_recognition._face.load = lambda: None
    scene_understanding._scene.describe = lambda *_a, **_kw: {"description": "QA indoor room scene."}


_install_qa_stubs()
_bearer = HTTPBearer(auto_error=False)


async def _qa_user(credentials: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> dict:
    if credentials is None or credentials.credentials != "qa-valid-token":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or missing token")
    return {"uid": "qa-user-1", "email": "qa@smartvision.app", "email_verified": True}


app.dependency_overrides[get_current_user] = _qa_user

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")
