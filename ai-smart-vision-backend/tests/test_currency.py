from types import SimpleNamespace

import numpy as np
import pytest

from app.services import currency_service
from app.services.currency_service import CurrencyDetectionService


def test_currency_service_reports_missing_model_before_inference():
    service = CurrencyDetectionService()
    try:
        service.load()
    except RuntimeError as exc:
        assert "currency model" in str(exc).lower()
    else:
        assert service.model is not None


def test_currency_service_rejects_hall_ticket_false_positive(monkeypatch):
    service = CurrencyDetectionService()
    image = np.zeros((400, 600, 3), dtype=np.uint8)
    monkeypatch.setattr(currency_service, "_extract_ocr_text", lambda _crop: "UNIVERSITY HALL TICKET EXAM ROLL NO 2026")

    valid, denom = service._verify_candidate(image, [50.0, 50.0, 550.0, 350.0], 2000, 0.78)
    assert valid is False
    assert denom == 2000


def test_currency_service_accepts_verified_banknote(monkeypatch):
    service = CurrencyDetectionService()
    image = np.zeros((400, 600, 3), dtype=np.uint8)
    monkeypatch.setattr(currency_service, "_extract_ocr_text", lambda _crop: "RESERVE BANK OF INDIA 500 RUPEES")

    valid, denom = service._verify_candidate(image, [40.0, 60.0, 560.0, 340.0], 500, 0.79)
    assert valid is True
    assert denom == 500


@pytest.mark.parametrize(
    ("label", "denomination", "spoken"),
    [("50", 50, "fifty"), ("100", 100, "one hundred"), ("200", 200, "two hundred"), ("500", 500, "five hundred")],
)
def test_currency_service_maps_rupee_classes_and_voice(label, denomination, spoken):
    class Tensor:
        def __init__(self, value):
            self.value = value

        def __getitem__(self, _index):
            return self

        def cpu(self):
            return self

        def numpy(self):
            return self.value

    class Model:
        names = {0: label}
        boxes = [SimpleNamespace(conf=Tensor(0.94), cls=Tensor(0))]

        def predict(self, *_args, **_kwargs):
            return [SimpleNamespace(boxes=self.boxes, names=self.names)]

    service = CurrencyDetectionService()
    service.model = Model()
    service.load = lambda: None

    result, voice = service.detect(np.zeros((100, 100, 3), dtype=np.uint8))

    assert result["denomination"] == denomination
    assert result["confidence"] == 0.94
    assert f"{spoken} rupee note" in voice
