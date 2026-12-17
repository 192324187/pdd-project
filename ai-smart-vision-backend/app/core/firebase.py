import logging
from pathlib import Path
from typing import Optional

from app.core.config import get_settings

logger = logging.getLogger(__name__)
_db = None
_auth = None


def init_firebase() -> None:
    global _db, _auth
    settings = get_settings()
    try:
        import firebase_admin
        from firebase_admin import auth, credentials, firestore

        if not firebase_admin._apps:
            cred_path = settings.firebase_credentials_path
            if cred_path:
                path = Path(cred_path)
                if not path.is_absolute():
                    path = Path.cwd() / path
                if not path.exists():
                    logger.warning("Firebase credentials file not found: %s", path)
                    return
                firebase_admin.initialize_app(credentials.Certificate(str(path)), {
                    "projectId": settings.firebase_project_id,
                })
            else:
                firebase_admin.initialize_app()
        _auth = auth
        _db = firestore.client()
    except Exception as exc:
        logger.warning("Firebase unavailable: %s", exc)


def get_firestore():
    if _db is None:
        init_firebase()
    return _db


def get_firebase_auth():
    if _auth is None:
        init_firebase()
    return _auth
