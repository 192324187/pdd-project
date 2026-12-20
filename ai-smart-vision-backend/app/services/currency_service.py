import logging
import re
from pathlib import Path

from app.core.config import get_settings
from app.services.ocr_service import get_ocr_service
from app.services.voice_service import VoiceService
from app.utils.image_processing import resize_image

logger = logging.getLogger(__name__)

_DOCUMENT_KEYWORDS = {
    "hall", "ticket", "admit", "exam", "examination", "roll", "university",
    "college", "school", "student", "certificate", "invoice", "receipt",
    "syllabus", "marks", "semester", "registration", "aadhaar", "passport",
    "license", "timetable", "schedule", "department", "candidate", "signature",
    "principal", "controller", "subject", "faculty", "institute", "academy",
}
_CURRENCY_KEYWORDS = {"reserve", "bank", "india", "rupee", "rupees", "bharatiya", "governor"}
_VALID_DENOMINATIONS = {10, 20, 50, 100, 200, 500, 2000}


def _extract_ocr_text(crop) -> str:
    ocr = get_ocr_service()
    try:
        data, _ = ocr.read_text(crop)
        return str(data.get("extracted_text") or "").strip()
    except Exception as exc:
        logger.debug("Currency OCR cross-check skipped: %s", exc)
        return ""


class CurrencyDetectionService:
    def __init__(self):
        self.model = None

    def load(self) -> None:
        if self.model is not None:
            return
        settings = get_settings()
        path = Path(settings.currency_model_path)
        if not path.is_absolute():
            path = Path.cwd() / path
        if not path.exists():
            raise RuntimeError("Custom currency model not found. Place it at trained_models/currency_detection/best.pt")
        try:
            from ultralytics import YOLO
            self.model = YOLO(str(path))
            logger.info("Currency model loaded: %s", path)
        except Exception as exc:
            raise RuntimeError("Currency model could not be loaded") from exc

    def _parse_denomination(self, label: str) -> int | None:
        match = re.search(r"(?:^|[^0-9])(10|20|50|100|200|500|2000)(?:[^0-9]|$)", label)
        if match:
            return int(match.group(1))
        normalized = label.lower().replace("_", " ").replace("-", " ")
        words = {
            "ten": 10, "twenty": 20, "fifty": 50,
            "one hundred": 100, "hundred": 100,
            "two hundred": 200, "two thousand": 2000,
            "five hundred": 500,
        }
        return next(
            (value for text, value in sorted(words.items(), key=lambda item: -len(item[0])) if text in normalized),
            None,
        )

    def _verify_candidate(self, image, box_coords: list[float], denomination: int, confidence: float) -> tuple[bool, int]:
        height, width = image.shape[:2]
        x1, y1, x2, y2 = [int(round(v)) for v in box_coords]
        box_area = max(0, x2 - x1) * max(0, y2 - y1)
        if height * width == 0 or box_area / (height * width) < 0.03:
            return False, denomination

        pad_x = int((x2 - x1) * 0.08)
        pad_y = int((y2 - y1) * 0.08)
        crop = image[max(0, y1 - pad_y):min(height, y2 + pad_y), max(0, x1 - pad_x):min(width, x2 + pad_x)]
        ocr_text = _extract_ocr_text(crop)
        if not ocr_text:
            if denomination == 2000 and confidence < 0.85:
                return False, denomination
            return confidence >= 0.68, denomination

        words = set(re.findall(r"[a-z]+", ocr_text.lower()))
        if words & _DOCUMENT_KEYWORDS:
            logger.info("Rejected non-currency document keywords in crop: %s", sorted(words & _DOCUMENT_KEYWORDS))
            return False, denomination

        has_currency_word = bool(words & _CURRENCY_KEYWORDS)
        ocr_numbers = {int(n) for n in re.findall(r"\b(10|20|50|100|200|500|2000)\b", ocr_text)}
        if len(words) >= 10 and not has_currency_word and not ocr_numbers:
            logger.info("Rejected text-heavy non-currency crop (%d words)", len(words))
            return False, denomination

        if denomination == 2000 and 2000 not in ocr_numbers and not has_currency_word and confidence < 0.88:
            return False, denomination

        if ocr_numbers and denomination not in ocr_numbers:
            if len(ocr_numbers) == 1 and has_currency_word:
                corrected = next(iter(ocr_numbers))
                if corrected in _VALID_DENOMINATIONS:
                    return True, corrected
            if not has_currency_word and confidence < 0.88:
                return False, denomination

        return True, denomination

    def detect(self, image, lang: str = "en"):
        self.load()
        image = resize_image(image, 640)
        results = self.model.predict(image, conf=0.65, iou=0.45, imgsz=640, verbose=False)
        height, width = image.shape[:2]
        raw_candidates = []
        for result in results:
            for box in result.boxes:
                confidence = float(box.conf[0].cpu().numpy())
                class_id = int(box.cls[0].cpu().numpy())
                label = str(result.names[class_id]).strip()
                denomination = self._parse_denomination(label)
                if denomination is not None:
                    xyxy = getattr(box, "xyxy", None)
                    coords = xyxy[0].cpu().numpy().tolist() if xyxy is not None else [0.0, 0.0, float(width), float(height)]
                    raw_candidates.append({
                        "denomination": denomination,
                        "confidence": round(confidence, 3),
                        "label": label,
                        "box": coords,
                    })
        raw_candidates.sort(key=lambda item: item["confidence"], reverse=True)

        candidates = []
        for item in raw_candidates[:3]:
            valid, final_denom = self._verify_candidate(image, item["box"], item["denomination"], item["confidence"])
            if valid:
                candidates.append({
                    "denomination": final_denom,
                    "confidence": item["confidence"],
                    "label": str(final_denom) if final_denom != item["denomination"] else item["label"],
                })

        if not candidates:
            return {
                "currency": "INR",
                "currency_name": "Indian Rupee",
                "country": "India",
                "denomination": None,
                "status": "Not Money",
                "confidence": None,
            }, VoiceService(lang).currency_description(None)

        best = candidates[0]
        voice = VoiceService(lang).currency_description(best["denomination"], "INR", "Indian Rupee", "India")
        return {
            "currency": "INR",
            "currency_name": "Indian Rupee",
            "country": "India",
            "denomination": best["denomination"],
            "status": "Detected",
            "confidence": best["confidence"],
            "candidates": candidates,
        }, voice

    def detect_international_ocr(self, image, lang: str = "en") -> tuple[dict, str] | None:
        if not hasattr(image, "shape"):
            return None
        resized = resize_image(image, 960)
        ocr_text = _extract_ocr_text(resized)
        if not ocr_text:
            return None
        words = set(re.findall(r"[a-z]+", ocr_text.lower()))
        if words & _DOCUMENT_KEYWORDS:
            return None

        lower = ocr_text.lower()
        currency_rules = [
            (("reserve bank of india", "bharatiya", "rupees", "rupee"), "INR", "Indian Rupee", "India", {1, 2, 5, 10, 20, 50, 100, 200, 500, 2000}),
            (("federal reserve", "united states of america", "dollar", "dollars"), "USD", "US Dollar", "United States", {1, 2, 5, 10, 20, 50, 100}),
            (("euro", "euros", "bce ecb", "ezb"), "EUR", "Euro", "Eurozone", {5, 10, 20, 50, 100, 200, 500}),
            (("bank of england", "pounds", "pound sterling"), "GBP", "British Pound", "United Kingdom", {5, 10, 20, 50}),
            (("united arab emirates", "dirham", "dirhams", "central bank of the uae"), "AED", "UAE Dirham", "United Arab Emirates", {5, 10, 20, 50, 100, 200, 500, 1000}),
            (("saudi", "riyal", "riyals", "sama"), "SAR", "Saudi Riyal", "Saudi Arabia", {1, 5, 10, 50, 100, 500}),
            (("bank of japan", "nippon", "yen"), "JPY", "Japanese Yen", "Japan", {1000, 2000, 5000, 10000}),
        ]
        numbers = [int(n) for n in re.findall(r"\b(\d{1,5})\b", lower)]
        for markers, code, cname, country, valid_amounts in currency_rules:
            if any(marker in lower for marker in markers):
                matched = next((n for n in numbers if n in valid_amounts), None)
                if matched is not None:
                    voice = VoiceService(lang).currency_description(matched, code, cname, country)
                    return {
                        "currency": code,
                        "currency_name": cname,
                        "country": country,
                        "denomination": matched,
                        "status": "Detected",
                        "confidence": 0.85,
                    }, voice
        return None
