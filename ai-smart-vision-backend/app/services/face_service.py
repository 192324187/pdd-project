import json
import logging
from pathlib import Path

import cv2
import numpy as np

from app.core.config import BASE_DIR, get_settings
from app.core.firebase import get_firestore

logger = logging.getLogger(__name__)
_LOCAL_FACE_STORE = BASE_DIR / ".local_data" / "face_profiles.json"
_FIRESTORE_DISABLED_CLIENTS: set[int] = set()


def _is_missing_database_error(exc: Exception) -> bool:
    return "does not exist" in str(exc).lower() or type(exc).__name__ == "NotFound"


def _load_local_faces() -> list[dict]:
    if not _LOCAL_FACE_STORE.exists():
        return []
    try:
        return json.loads(_LOCAL_FACE_STORE.read_text(encoding="utf-8"))
    except Exception:
        return []


def _save_local_faces(records: list[dict]) -> None:
    _LOCAL_FACE_STORE.parent.mkdir(parents=True, exist_ok=True)
    _LOCAL_FACE_STORE.write_text(json.dumps(records), encoding="utf-8")


def _query_firestore_faces(db, uid: str) -> list[dict]:
    from google.cloud.firestore_v1.base_query import FieldFilter
    docs = db.collection("face_profiles").where(filter=FieldFilter("uid", "==", uid)).stream()
    return [doc.to_dict() | {"face_id": doc.id} for doc in docs]


class FaceRecognitionService:
    def __init__(self):
        self._face_recognition = None
        self._detector = None
        self._recognizer = None

    def load(self) -> None:
        if self._detector is not None and self._recognizer is not None:
            return
        try:
            import cv2
            settings = get_settings()
            model_dir = Path.cwd() / "trained_models" / "face_recognition"
            detector_path = model_dir / "face_detection_yunet.onnx"
            recognizer_path = model_dir / "face_recognition_sface.onnx"
            if not detector_path.exists() or not recognizer_path.exists():
                raise RuntimeError("OpenCV face recognition models are missing")
            detector = cv2.FaceDetectorYN.create(str(detector_path), "", (320, 320), 0.6, 0.3, 5000)
            recognizer = cv2.FaceRecognizerSF.create(str(recognizer_path), "")
            self._detector = detector
            self._recognizer = recognizer
            self._face_recognition = True
        except Exception as exc:
            raise RuntimeError("OpenCV face recognition is unavailable") from exc

    def _rgb(self, image: np.ndarray) -> np.ndarray:
        return cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

    def get_embedding(self, image: np.ndarray) -> list[float]:
        self.load()
        import cv2
        height, width = image.shape[:2]
        self._detector.setInputSize((width, height))
        _, faces = self._detector.detect(image)
        if faces is None or len(faces) == 0:
            raise RuntimeError("No face was detected")
        face = max(faces, key=lambda item: float(item[2]) * float(item[3]))
        aligned = self._recognizer.alignCrop(image, face)
        feature = self._recognizer.feature(aligned).flatten()
        return feature.astype(np.float32).tolist()

    def list_profiles(self, uid: str) -> list[dict]:
        db = get_firestore()
        if db is not None and id(db) not in _FIRESTORE_DISABLED_CLIENTS:
            try:
                return [
                    {"face_id": item.get("face_id", ""), "display_name": item.get("display_name", "")}
                    for item in _query_firestore_faces(db, uid)
                ]
            except Exception as exc:
                if _is_missing_database_error(exc):
                    _FIRESTORE_DISABLED_CLIENTS.add(id(db))
                logger.warning("Firestore face lookup unavailable, using local store: %s", exc)
        return [
            {"face_id": item["face_id"], "display_name": item.get("display_name", "")}
            for item in _load_local_faces()
            if item.get("uid") == uid
        ]

    def enroll(self, uid: str, face_name: str, image: np.ndarray) -> dict:
        import uuid
        embedding = self.get_embedding(image)
        face_id = str(uuid.uuid4())
        record = {
            "face_id": face_id,
            "uid": uid,
            "display_name": face_name,
            "embedding": embedding,
            "consent_confirmed": True,
        }
        db = get_firestore()
        if db is not None and id(db) not in _FIRESTORE_DISABLED_CLIENTS:
            try:
                db.collection("face_profiles").document(face_id).set(record)
                return {"face_id": face_id, "display_name": face_name}
            except Exception as exc:
                if _is_missing_database_error(exc):
                    _FIRESTORE_DISABLED_CLIENTS.add(id(db))
                logger.warning("Firestore face enrollment unavailable, using local store: %s", exc)
        records = _load_local_faces()
        records.append(record)
        _save_local_faces(records)
        return {"face_id": face_id, "display_name": face_name}

    def recognize(self, uid: str, image: np.ndarray) -> dict:
        embedding = np.asarray(self.get_embedding(image), dtype=np.float32)
        settings = get_settings()
        records = None
        db = get_firestore()
        if db is not None and id(db) not in _FIRESTORE_DISABLED_CLIENTS:
            try:
                records = _query_firestore_faces(db, uid)
            except Exception as exc:
                if _is_missing_database_error(exc):
                    _FIRESTORE_DISABLED_CLIENTS.add(id(db))
                logger.warning("Firestore face lookup unavailable, using local store: %s", exc)
        if records is None:
            records = [item for item in _load_local_faces() if item.get("uid") == uid]
        best_name = "Unknown Person"
        best_distance = None
        best_face_id = None
        for record in records:
            stored = np.asarray(record.get("embedding", []), dtype=np.float32)
            if stored.size != embedding.size:
                continue
            denominator = float(np.linalg.norm(embedding) * np.linalg.norm(stored))
            if denominator == 0:
                continue
            similarity = float(np.dot(embedding, stored) / denominator)
            distance = 1.0 - similarity
            if best_distance is None or distance < best_distance:
                best_distance = distance
                best_name = record.get("display_name", "Registered Contact")
                best_face_id = record.get("face_id")
        if best_distance is None:
            status = "Unknown Person"
            return {"identity": "Unknown Person", "status": status, "match_distance": None, "face_id": None}
        tolerance = max(settings.face_tolerance, 0.62)
        logger.info("Face match check for uid=%s best_name=%s distance=%.4f tolerance=%.4f", uid, best_name, best_distance, tolerance)
        if best_distance <= tolerance:
            status = "Known Person"
            return {"identity": best_name, "status": status, "match_distance": round(best_distance, 4), "face_id": best_face_id}
        return {"identity": "Unknown Person", "status": "Unknown Person", "match_distance": round(best_distance, 4), "face_id": None}

    def delete(self, uid: str, face_id: str) -> bool:
        db = get_firestore()
        if db is not None and id(db) not in _FIRESTORE_DISABLED_CLIENTS:
            try:
                ref = db.collection("face_profiles").document(face_id)
                doc = ref.get()
                if not doc.exists:
                    return False
                record = doc.to_dict()
                if record.get("uid") != uid:
                    raise PermissionError("You cannot delete this face profile")
                ref.delete()
                return True
            except PermissionError:
                raise
            except Exception as exc:
                if _is_missing_database_error(exc):
                    _FIRESTORE_DISABLED_CLIENTS.add(id(db))
                logger.warning("Firestore face deletion unavailable, using local store: %s", exc)
        records = _load_local_faces()
        target = next((item for item in records if item.get("face_id") == face_id), None)
        if target is None:
            return False
        if target.get("uid") != uid:
            raise PermissionError("You cannot delete this face profile")
        _save_local_faces([item for item in records if item.get("face_id") != face_id])
        return True
