import hashlib
import json
import logging
import time
from typing import Any

from firebase_admin import firestore

from app.core.firebase import get_firestore

logger = logging.getLogger(__name__)
_LIVE_HISTORY_WINDOW_SECONDS = 60
_recent_live_history: dict[tuple[str, str, str], tuple[float, str]] = {}
_FIRESTORE_DISABLED_CLIENTS: set[int] = set()


def _live_history_key(uid: str, module: str, data: Any) -> tuple[str, str, str] | None:
    if not isinstance(data, dict):
        return None
    if module == "object_detection":
        semantic_data = sorted(
            (str(item.get("name") or ""), str(item.get("position") or ""))
            for item in data.get("objects", [])
            if isinstance(item, dict)
        )
    elif module == "currency_detection":
        semantic_data = (data.get("currency"), data.get("denomination"), data.get("status"))
    elif module == "navigation":
        semantic_data = (
            data.get("direction"),
            data.get("left_obstacles"),
            data.get("center_obstacles"),
            data.get("right_obstacles"),
        )
    else:
        return None
    signature = hashlib.sha256(
        json.dumps(semantic_data, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    ).hexdigest()
    return uid, module, signature


def save_detection_history(
    uid: str,
    module: str,
    data: Any,
    voice_response: str,
) -> str:
    now = time.monotonic()
    if len(_recent_live_history) > 1000:
        expired = [
            key for key, (saved_at, _) in _recent_live_history.items()
            if now - saved_at >= _LIVE_HISTORY_WINDOW_SECONDS
        ]
        for key in expired:
            del _recent_live_history[key]

    cache_key = _live_history_key(uid, module, data)
    if cache_key is not None:
        cached = _recent_live_history.get(cache_key)
        if cached and now - cached[0] < _LIVE_HISTORY_WINDOW_SECONDS:
            return cached[1]

    db = get_firestore()
    if db is None or id(db) in _FIRESTORE_DISABLED_CLIENTS:
        if db is None:
            logger.warning("Firestore unavailable; scan history was not persisted")
        if cache_key is not None:
            _recent_live_history[cache_key] = (now, "")
        return ""
    try:
        document = (
            db.collection("users")
            .document(uid)
            .collection("detection_history")
            .document()
        )
        document.set({
            "uid": uid,
            "module": module,
            "data": data,
            "voice_response": voice_response,
            "created_at": firestore.SERVER_TIMESTAMP,
        })
        if cache_key is not None:
            _recent_live_history[cache_key] = (now, document.id)
        return document.id
    except Exception as exc:
        if "does not exist" in str(exc).lower() or type(exc).__name__ == "NotFound":
            _FIRESTORE_DISABLED_CLIENTS.add(id(db))
            logger.warning("Firestore database missing; skipping cloud %s history persistence", module)
        else:
            logger.exception("Could not save %s history", module)
        if cache_key is not None:
            _recent_live_history[cache_key] = (now, "")
        return ""
