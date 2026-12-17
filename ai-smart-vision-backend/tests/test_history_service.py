import pytest

from app.api import currency_detection
from app.services import history_service


class FakeDocument:
    id = "history-123"

    def __init__(self):
        self.saved_record = None

    def set(self, record):
        self.saved_record = record


class FakeCollection:
    def __init__(self, document, expected_id="user-1"):
        self.document_ref = document
        self.expected_id = expected_id

    def document(self, document_id=None):
        if document_id is not None:
            assert document_id == self.expected_id
            return self.document_ref
        return self.document_ref


class FakeUserDocument:
    def __init__(self, history_collection):
        self.history_collection = history_collection

    def collection(self, name):
        assert name == "detection_history"
        return self.history_collection


class FakeFirestore:
    def __init__(self, document, expected_uid="user-1"):
        history_collection = FakeCollection(document, expected_uid)
        self.user_document = FakeUserDocument(history_collection)
        self.users_collection = FakeCollection(self.user_document, expected_uid)

    def collection(self, name):
        assert name == "users"
        return self.users_collection


def test_save_detection_history_stores_results_without_uploaded_image(monkeypatch):
    document = FakeDocument()
    monkeypatch.setattr(history_service, "get_firestore", lambda: FakeFirestore(document))
    monkeypatch.setattr(history_service.firestore, "SERVER_TIMESTAMP", "server-time")

    history_id = history_service.save_detection_history(
        "user-1",
        "object_detection",
        {"objects": [{"name": "chair"}]},
        "A chair is ahead.",
    )

    assert history_id == "history-123"
    assert document.saved_record == {
        "uid": "user-1",
        "module": "object_detection",
        "data": {"objects": [{"name": "chair"}]},
        "voice_response": "A chair is ahead.",
        "created_at": "server-time",
    }
    assert "image" not in document.saved_record


def test_save_detection_history_is_optional_when_firestore_is_unavailable(monkeypatch):
    monkeypatch.setattr(history_service, "get_firestore", lambda: None)

    history_id = history_service.save_detection_history("user-1", "object_detection", {}, "")

    assert history_id == ""


def test_live_scan_history_deduplicates_frame_variation(monkeypatch):
    history_service._recent_live_history.clear()
    document = FakeDocument()
    writes = []
    original_set = document.set

    def record_write(record):
        writes.append(record)
        document.id = f"history-{len(writes)}"
        original_set(record)

    monkeypatch.setattr(document, "set", record_write)
    monkeypatch.setattr(history_service, "get_firestore", lambda: FakeFirestore(document, expected_uid="live-user"))
    monkeypatch.setattr(history_service.firestore, "SERVER_TIMESTAMP", "server-time")

    first_id = history_service.save_detection_history(
        "live-user",
        "object_detection",
        {"objects": [{"name": "chair", "position": "Center", "width_px": 110}]},
        "A chair is ahead.",
    )
    repeated_id = history_service.save_detection_history(
        "live-user",
        "object_detection",
        {"objects": [{"name": "chair", "position": "Center", "width_px": 116}]},
        "A chair is ahead.",
    )
    changed_id = history_service.save_detection_history(
        "live-user",
        "object_detection",
        {"objects": [{"name": "chair", "position": "Right", "width_px": 116}]},
        "A chair is on your right.",
    )

    assert first_id == repeated_id
    assert changed_id != first_id
    assert len(writes) == 2


@pytest.mark.asyncio
async def test_currency_endpoint_persists_result_and_returns_history_id(monkeypatch):
    data = {"currency": "INR", "denomination": 500}
    saved = {}

    async def decode_image(_file):
        return object(), b"image bytes are not persisted"

    def save_history(uid, module, result, voice):
        saved.update(uid=uid, module=module, data=result, voice=voice)
        return "history-456"

    monkeypatch.setattr(currency_detection, "validate_and_decode_image", decode_image)
    monkeypatch.setattr(currency_detection._currency, "detect", lambda _image: (data, "Five hundred rupees."))
    monkeypatch.setattr(currency_detection, "save_detection_history", save_history)

    response = await currency_detection.currency_detection(None, {"uid": "user-2"})

    assert response["history_id"] == "history-456"
    assert response["data"] == data
    assert saved == {
        "uid": "user-2",
        "module": "currency_detection",
        "data": data,
        "voice": "Five hundred rupees.",
    }


@pytest.mark.asyncio
async def test_currency_endpoint_does_not_save_an_unknown_prediction(monkeypatch):
    async def decode_image(_file):
        return object(), b"image"

    monkeypatch.setattr(currency_detection, "validate_and_decode_image", decode_image)
    monkeypatch.setattr(
        currency_detection._currency,
        "detect",
        lambda _image: (
            {"currency": "INR", "denomination": None, "status": "Unknown Currency", "confidence": None},
            "This currency could not be identified reliably.",
        ),
    )
    monkeypatch.setattr(
        currency_detection,
        "save_detection_history",
        lambda *_args: (_ for _ in ()).throw(AssertionError("Unknown results should not be saved")),
    )

    response = await currency_detection.currency_detection(None, {"uid": "user-2"})

    assert response["success"] is True
    assert "history_id" not in response


@pytest.mark.asyncio
async def test_history_endpoint_handles_firestore_errors_gracefully(monkeypatch):
    from fastapi import HTTPException
    from app.api import history as history_api

    class FailingFirestore:
        def collection(self, _name):
            raise RuntimeError("Firestore connection error")

    monkeypatch.setattr(history_api, "get_firestore", lambda: FailingFirestore())

    with pytest.raises(HTTPException) as exc:
        await history_api.get_history(limit=10, user={"uid": "user-1"})
    assert exc.value.status_code == 503
