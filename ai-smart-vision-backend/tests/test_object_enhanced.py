import pytest

from app.api import object_detection


@pytest.mark.asyncio
async def test_enhanced_description_failure_is_returned_explicitly(monkeypatch):
    async def decode_image(_file):
        return object(), b"image"

    monkeypatch.setattr(object_detection, "validate_and_decode_image", decode_image)
    monkeypatch.setattr(object_detection._object_service, "detect", lambda _image: [])
    monkeypatch.setattr(
        object_detection._scene_service,
        "describe",
        lambda *_args: (_ for _ in ()).throw(RuntimeError("provider error")),
    )

    response = await object_detection.object_detection(
        file=None,
        user={"uid": "user-1"},
        record_history=False,
        enhanced=True,
    )

    assert response["success"] is False
    assert response["error"]["code"] == "ENHANCED_DESCRIPTION_ERROR"
    assert "Turn them off" in response["voice_response"]
