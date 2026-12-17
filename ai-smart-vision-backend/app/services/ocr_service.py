import logging

import cv2

from app.core.config import get_settings
from app.services.voice_service import VoiceService
from app.utils.image_processing import preprocess_for_ocr, resize_image

logger = logging.getLogger(__name__)


class OCRService:
    def __init__(self):
        self.reader = None

    def load(self) -> None:
        if self.reader is not None:
            return
        try:
            import easyocr
            settings = get_settings()
            languages = [item.strip() for item in settings.ocr_languages.split(",") if item.strip()] or ["en"]
            self.reader = easyocr.Reader(languages, gpu=False)
            logger.info("EasyOCR loaded for languages: %s", languages)
        except Exception as exc:
            logger.warning("EasyOCR unavailable: %s", exc)

    def read_text(self, image, lang: str = "en"):
        self.load()
        if self.reader is None:
            raise RuntimeError("OCR model is unavailable")
        processed = preprocess_for_ocr(image)
        output = self.reader.readtext(processed, paragraph=True)
        lines = []
        for item in output:
            if isinstance(item, (tuple, list)) and len(item) >= 2:
                text = str(item[1]).strip()
                confidence = float(item[2]) if len(item) >= 3 and item[2] is not None else None
            else:
                text = str(item).strip()
                confidence = None
            if text:
                lines.append({"text": text, "confidence": round(confidence, 3) if confidence is not None else None})
        extracted = " ".join(line["text"] for line in lines)
        voice = VoiceService(lang).ocr_description(extracted)
        return {"extracted_text": extracted, "lines": lines}, voice


_shared_ocr_service: OCRService | None = None


def get_ocr_service() -> OCRService:
    global _shared_ocr_service
    if _shared_ocr_service is None:
        _shared_ocr_service = OCRService()
    return _shared_ocr_service
