"""Standalone FastAPI QA server subprocess supporting deterministic end-to-end QA scenarios."""

from __future__ import annotations

import os
from pathlib import Path
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "ai-smart-vision-backend"

os.environ["CORS_ORIGINS"] = "*"
os.environ.setdefault("FIREBASE_API_KEY", "qa-firebase-key")
_yolo_dir = BACKEND_DIR / ".local_data" / "ultralytics"
_yolo_dir.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("YOLO_CONFIG_DIR", str(_yolo_dir))

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi import Depends, HTTPException, Request, status  # noqa: E402
from fastapi.responses import HTMLResponse  # noqa: E402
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
from app.services.voice_service import VoiceService  # noqa: E402

get_settings.cache_clear()
from app.main import app  # noqa: E402

_LOCK = threading.Lock()
_DEFAULT_SCENARIO = {
    "objects": [{"name": "chair", "confidence": 0.92, "position": "Center", "width_px": 120, "height_px": 140}],
    "enhanced_description": None,
    "enhanced_error": False,
    "currency_denomination": None,
    "currency_status": "Not Money",
    "currency_confidence": None,
    "ocr_text": "SMART VISION QA SIGN",
    "delay_ms": 0,
    "force_502": False,
    "history_empty": False,
    "cloud_history_unavailable": False,
    "history_error": False,
    "no_face": False,
}
_SCENARIO: dict = dict(_DEFAULT_SCENARIO)
_FACES_BY_UID: dict[str, list[dict]] = {}
_HISTORY_BY_UID: dict[str, list[dict]] = {}
_PROFILE_BY_UID: dict[str, dict] = {"qa-user-1": {"display_name": "Lakshmi", "email": "qa@smartvision.app"}}


class _FakeSnap:
    def __init__(self, doc_id: str, data: dict | None, exists: bool = True):
        self.id = doc_id
        self._data = data or {}
        self.exists = exists

    def to_dict(self):
        return dict(self._data)


class _FakeQuery:
    def __init__(self, items: list[_FakeSnap]):
        self._items = items

    def where(self, *_a, **_kw):
        return self

    def order_by(self, *_a, **_kw):
        return self

    def limit(self, n, *_a, **_kw):
        return _FakeQuery(self._items[:n])

    def stream(self):
        if _SCENARIO.get("history_error"):
            raise RuntimeError("Simulated Firestore error")
        return list(self._items)


class _FakeDoc:
    def __init__(self, col_name: str, doc_id: str, parent_uid: str | None = None):
        self.col_name = col_name
        self.id = doc_id
        self.parent_uid = parent_uid

    def get(self):
        if self.col_name == "users":
            data = _PROFILE_BY_UID.get(self.id, {"display_name": "Lakshmi", "email": "qa@smartvision.app"})
            return _FakeSnap(self.id, data, True)
        return _FakeSnap(self.id, {}, True)

    def set(self, data: dict, merge: bool = False):
        if self.col_name == "users":
            cur = _PROFILE_BY_UID.setdefault(self.id, {})
            if merge:
                cur.update(data)
            else:
                _PROFILE_BY_UID[self.id] = dict(data)
        elif self.col_name == "detection_history" and self.parent_uid:
            items = _HISTORY_BY_UID.setdefault(self.parent_uid, [])
            clean = {
                k: (v if isinstance(v, (str, int, float, bool, list, dict, type(None))) else "2026-12-18T00:00:00Z")
                for k, v in data.items()
            }
            items.insert(0, {"id": f"hist-{len(items)+1}", **clean})

    def delete(self):
        if self.col_name == "detection_history" and self.parent_uid:
            items = _HISTORY_BY_UID.get(self.parent_uid, [])
            _HISTORY_BY_UID[self.parent_uid] = [i for i in items if i.get("id") != self.id]

    def collection(self, name: str):
        return _FakeCol(name, parent_uid=self.id)


class _FakeCol(_FakeQuery):
    def __init__(self, name: str, parent_uid: str | None = None):
        self.name = name
        self.parent_uid = parent_uid
        if name == "detection_history" and parent_uid:
            items = [] if _SCENARIO.get("history_empty") else _HISTORY_BY_UID.get(parent_uid, [])
            snaps = [_FakeSnap(i.get("id", "h1"), i, True) for i in items]
        else:
            snaps = []
        super().__init__(snaps)

    def document(self, doc_id: str | None = None):
        return _FakeDoc(self.name, doc_id or f"doc-{int(time.time()*1000)}", parent_uid=self.parent_uid)


class _FakeDb:
    def collection(self, name: str):
        return _FakeCol(name)


class _FakeFirebaseAuth:
    def revoke_refresh_tokens(self, _uid: str) -> None:
        return None

    def get_user(self, uid: str):
        prof = _PROFILE_BY_UID.get(uid, {"display_name": "Lakshmi", "email": "qa@smartvision.app"})
        return type("U", (), {"uid": uid, "display_name": prof.get("display_name", "Lakshmi"), "email": prof.get("email", "qa@smartvision.app")})()

    def update_user(self, uid: str, display_name: str = "") -> None:
        _PROFILE_BY_UID.setdefault(uid, {})["display_name"] = display_name


async def _fake_firebase_identity(operation: str, payload: dict) -> dict:
    if _SCENARIO.get("delay_ms"):
        time.sleep(_SCENARIO["delay_ms"] / 1000.0)
    email = (payload.get("email") or "").strip().lower()
    password = payload.get("password") or ""
    if operation == "signInWithPassword" and ("wrong" in email or "unknown" in email or password == "wrongpass"):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password.")
    if operation == "signUp" and "exists" in email:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "An account with this email already exists.")
    if operation == "sendOobCode":
        return {"email": email}
    return {
        "localId": "qa-user-1",
        "email": email or "qa@smartvision.app",
        "displayName": payload.get("displayName") or "Lakshmi",
        "idToken": "qa-valid-token",
        "refreshToken": "qa-refresh-token",
    }


def _maybe_delay() -> None:
    if _SCENARIO.get("delay_ms"):
        time.sleep(_SCENARIO["delay_ms"] / 1000.0)


def _install_qa_stubs() -> None:
    fake_db = _FakeDb()
    fake_auth = _FakeFirebaseAuth()
    main_mod.init_firebase = lambda: None
    firebase_mod.init_firebase = lambda: None
    firebase_mod.get_firebase_auth = lambda: fake_auth
    firebase_mod.get_firestore = lambda: fake_db
    auth_api.get_firebase_auth = lambda: fake_auth
    auth_api.get_firestore = lambda: fake_db
    auth_api.firebase_identity = _fake_firebase_identity
    history_api.get_firestore = lambda: None if _SCENARIO.get("history_error") else fake_db
    history_service_mod.get_firestore = lambda: None if _SCENARIO.get("cloud_history_unavailable") else fake_db
    face_service_mod.get_firestore = lambda: fake_db

    def _detect_objects(_img):
        _maybe_delay()
        return list(_SCENARIO["objects"])

    for svc in (object_detection._object_service, navigation._object, obstacle_detection._object):
        svc.load = lambda: None
        svc.detect = _detect_objects

    def _read_ocr(_img):
        _maybe_delay()
        text = _SCENARIO.get("ocr_text", "")
        return {"extracted_text": text}, (f"The text says: {text}" if text else "No readable text was found.")

    text_reading._ocr.load = lambda: None
    text_reading._ocr.read_text = _read_ocr

    def _detect_currency(_img):
        _maybe_delay()
        denom = _SCENARIO.get("currency_denomination")
        status_label = _SCENARIO.get("currency_status", "Not Money")
        conf = _SCENARIO.get("currency_confidence")
        if denom:
            return {"currency": "INR", "denomination": denom, "status": "Detected", "confidence": conf or 0.93}, VoiceService("en").currency_description(denom)
        return {"currency": "INR", "denomination": None, "status": status_label, "confidence": None}, "Not money. No Indian currency note was detected."

    currency_detection._currency.load = lambda: None
    currency_detection._currency.detect = _detect_currency

    def _list_faces(uid: str) -> list[dict]:
        return [{"face_id": f["face_id"], "display_name": f["display_name"]} for f in _FACES_BY_UID.get(uid, [])]

    def _enroll_face(uid: str, name: str, _img) -> dict:
        _maybe_delay()
        if _SCENARIO.get("no_face"):
            raise RuntimeError("No face was detected")
        faces = _FACES_BY_UID.setdefault(uid, [])
        fid = f"face-{len(faces)+1}"
        faces.append({"face_id": fid, "display_name": name})
        return {"face_id": fid, "display_name": name, "enrolled": True}

    def _recognize_face(uid: str, _img) -> dict:
        _maybe_delay()
        if _SCENARIO.get("no_face"):
            raise RuntimeError("No face was detected")
        faces = _FACES_BY_UID.get(uid, [])
        if faces:
            return {"identity": faces[-1]["display_name"], "status": "Known Person", "confidence": 0.91}
        return {"identity": "Unknown Person", "status": "Unknown Person", "confidence": None}

    def _delete_face(uid: str, face_id: str) -> bool:
        faces = _FACES_BY_UID.get(uid, [])
        before = len(faces)
        _FACES_BY_UID[uid] = [f for f in faces if f["face_id"] != face_id]
        return len(_FACES_BY_UID[uid]) < before

    face_recognition._face.load = lambda: None
    face_recognition._face.list_profiles = _list_faces
    face_recognition._face.enroll = _enroll_face
    face_recognition._face.recognize = _recognize_face
    face_recognition._face.delete = _delete_face

    def _describe_scene(_content, _ctype, lang="en"):
        _maybe_delay()
        if _SCENARIO.get("enhanced_error"):
            raise RuntimeError("Simulated Gemini unavailable")
        return {"description": _SCENARIO.get("enhanced_description") or f"QA scene description ({lang})."}

    scene_understanding._scene.describe = _describe_scene
    object_detection._scene_service.describe = _describe_scene

    class _FakeRefreshResp:
        def __init__(self, code: int, payload: dict):
            self.status_code = code
            self._payload = payload

        def json(self):
            return self._payload

    class _FakeRefreshClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_a):
            return False

        async def post(self, _url, data=None, **_kw):
            tok = (data or {}).get("refresh_token", "")
            if tok == "expired-refresh-token":
                return _FakeRefreshResp(400, {"error": {"message": "INVALID_REFRESH_TOKEN"}})
            return _FakeRefreshResp(200, {"user_id": "qa-user-1", "id_token": "qa-valid-token", "refresh_token": "qa-refresh-token"})

    auth_api.httpx.AsyncClient = lambda timeout=15.0: _FakeRefreshClient()


_install_qa_stubs()
_bearer = HTTPBearer(auto_error=False)


async def _qa_user(credentials: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> dict:
    if credentials is None or credentials.credentials != "qa-valid-token":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or missing token")
    return {"uid": "qa-user-1", "email": "qa@smartvision.app", "email_verified": True}


app.dependency_overrides[get_current_user] = _qa_user


@app.middleware("http")
async def _qa_fault_injector(request: Request, call_next):
    if _SCENARIO.get("force_502") and request.url.path.startswith("/api/vision"):
        return HTMLResponse("<html><body><h1>502 Bad Gateway</h1></body></html>", status_code=502)
    return await call_next(request)


@app.post("/__qa/scenario")
async def set_qa_scenario(payload: dict):
    with _LOCK:
        _SCENARIO.clear()
        _SCENARIO.update(_DEFAULT_SCENARIO)
        _SCENARIO.update(payload)
    return {"success": True, "scenario": _SCENARIO}


@app.post("/__qa/reset")
async def reset_qa_state():
    with _LOCK:
        _SCENARIO.clear()
        _SCENARIO.update(_DEFAULT_SCENARIO)
        _FACES_BY_UID.clear()
        _HISTORY_BY_UID.clear()
        _PROFILE_BY_UID.clear()
        _PROFILE_BY_UID["qa-user-1"] = {"display_name": "Lakshmi", "email": "qa@smartvision.app"}
    return {"success": True}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")
