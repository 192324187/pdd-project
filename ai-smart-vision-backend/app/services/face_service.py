import json
import logging
from pathlib import Path

import cv2
import numpy as np

from app.core.config import BASE_DIR, get_settings
from app.core.firebase import get_firestore
from app.utils.image_processing import resize_image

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
            detector = cv2.FaceDetectorYN.create(str(detector_path), "", (320, 320), 0.5, 0.3, 5000)
            recognizer = cv2.FaceRecognizerSF.create(str(recognizer_path), "")
            self._detector = detector
            self._recognizer = recognizer
            self._face_recognition = True
        except Exception as exc:
            raise RuntimeError("OpenCV face recognition is unavailable") from exc

    def _rgb(self, image: np.ndarray) -> np.ndarray:
        return cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

    def _detect_faces(self, image: np.ndarray):
        self.load()
        resized = resize_image(image, 640)
        height, width = resized.shape[:2]
        self._detector.setInputSize((width, height))
        _, faces = self._detector.detect(resized)
        return resized, faces

    def get_embedding(self, image: np.ndarray) -> list[float]:
        resized, faces = self._detect_faces(image)
        if faces is None or len(faces) == 0:
            raise RuntimeError("No face detected. Check again.")
        face = max(faces, key=lambda item: float(item[2]) * float(item[3]))
        aligned = self._recognizer.alignCrop(resized, face)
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

    def _load_user_records(self, uid: str) -> list[dict]:
        db = get_firestore()
        if db is not None and id(db) not in _FIRESTORE_DISABLED_CLIENTS:
            try:
                return _query_firestore_faces(db, uid)
            except Exception as exc:
                if _is_missing_database_error(exc):
                    _FIRESTORE_DISABLED_CLIENTS.add(id(db))
                logger.warning("Firestore face lookup unavailable, using local store: %s", exc)
        return [item for item in _load_local_faces() if item.get("uid") == uid]

    def _match_embedding(self, embedding: np.ndarray, records: list[dict], tolerance: float) -> tuple[str, str, float | None, str | None]:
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
        if best_distance is None or best_distance > tolerance:
            return "Unknown Person", "Unknown Person", round(best_distance, 4) if best_distance is not None else None, None
        return best_name, "Known Person", round(best_distance, 4), best_face_id

    def recognize(self, uid: str, image: np.ndarray) -> dict:
        resized, faces = self._detect_faces(image)
        if faces is None or len(faces) == 0:
            return {
                "identity": "No Face Detected",
                "status": "No Face",
                "match_distance": None,
                "face_id": None,
                "faces_detected": 0,
                "matched_names": [],
            }
        settings = get_settings()
        records = self._load_user_records(uid)
        tolerance = max(settings.face_tolerance, 0.62)
        ordered_faces = sorted(faces, key=lambda item: float(item[2]) * float(item[3]), reverse=True)
        matched_names: list[str] = []
        primary: tuple[str, str, float | None, str | None] | None = None
        for face in ordered_faces[:5]:
            aligned = self._recognizer.alignCrop(resized, face)
            embedding = self._recognizer.feature(aligned).flatten().astype(np.float32)
            match = self._match_embedding(embedding, records, tolerance)
            if primary is None or (primary[1] != "Known Person" and match[1] == "Known Person"):
                primary = match
            if match[1] == "Known Person" and match[0] not in matched_names:
                matched_names.append(match[0])
        assert primary is not None
        best_name, status, best_distance, best_face_id = primary
        local_expr = self._detect_local_expression(resized, ordered_faces[0])
        logger.info(
            "Face match check for uid=%s faces=%d best_name=%s status=%s expr=%s distance=%s tolerance=%.4f",
            uid, len(ordered_faces), best_name, status, local_expr, best_distance, tolerance,
        )
        return {
            "identity": best_name,
            "status": status,
            "match_distance": best_distance,
            "face_id": best_face_id,
            "faces_detected": len(ordered_faces),
            "matched_names": matched_names,
            "expression": local_expr,
            "action_guidance": "Say hello warmly." if local_expr == "smiling" else "",
        }

    def _detect_local_expression(self, resized: np.ndarray, face_box) -> str:
        try:
            x, y, w, h = [max(0, int(v)) for v in face_box[:4]]
            if w < 30 or h < 30:
                return "neutral"
            roi_y1 = y + int(h * 0.45)
            roi_y2 = min(resized.shape[0], y + h)
            roi_x2 = min(resized.shape[1], x + w)
            if roi_y2 <= roi_y1 or roi_x2 <= x:
                return "neutral"
            gray = cv2.cvtColor(resized[roi_y1:roi_y2, x:roi_x2], cv2.COLOR_BGR2GRAY)
            cascade_path = Path(cv2.data.haarcascades) / "haarcascade_smile.xml"
            if cascade_path.exists():
                smile_det = cv2.CascadeClassifier(str(cascade_path))
                smiles = smile_det.detectMultiScale(gray, scaleFactor=1.7, minNeighbors=20, minSize=(20, 12))
                if len(smiles) > 0:
                    return "smiling"
        except Exception:
            pass
        return "neutral"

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
