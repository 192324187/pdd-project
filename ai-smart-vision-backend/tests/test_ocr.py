from app.services.ocr_service import OCRService
from app.services.voice_service import VoiceService


def test_voice_service_has_fallback():
    service = VoiceService()
    assert "No objects" in service.object_description([])


def test_ocr_service_extracts_paragraph_list_without_coordinates(monkeypatch):
    import numpy as np

    class FakeReader:
        def readtext(self, _image, paragraph=True):
            assert paragraph is True
            return [[[[0, 0], [100, 0], [100, 30], [0, 30]], "EXIT 12 SMART VISION"]]

    service = OCRService()
    service.reader = FakeReader()
    monkeypatch.setattr(service, "load", lambda: None)

    data, voice = service.read_text(np.zeros((60, 120, 3), dtype=np.uint8))

    assert data["extracted_text"] == "EXIT 12 SMART VISION"
    assert "[" not in data["extracted_text"]
    assert voice == "The text says: EXIT 12 SMART VISION"


def test_voice_service_supports_preferred_indian_languages():
    for lang in ("te", "hi", "ml", "ta", "kn"):
        svc = VoiceService(lang)
        obj_msg = svc.object_description([{"name": "bottle", "position": "Center"}])
        cur_msg = svc.currency_description(500)
        face_msg = svc.face_description("Chandra", "Known Person")
        assert "bottle" in obj_msg
        assert cur_msg
        assert "Chandra" in face_msg
