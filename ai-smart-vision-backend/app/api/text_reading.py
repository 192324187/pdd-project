import logging

from fastapi import APIRouter, Depends, File, Query, UploadFile

from app.core.security import get_current_user
from app.services.history_service import save_detection_history
from app.services.ocr_service import get_ocr_service
from app.services.voice_service import VoiceService
from app.utils.image_processing import validate_and_decode_image
from app.utils.response_handler import success_response, failure_response

router = APIRouter(prefix="/api/vision", tags=["Vision"])
_ocr = get_ocr_service()
logger = logging.getLogger(__name__)


@router.post("/read-text")
async def read_text(
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user),
    lang: str = Query(default="en"),
):
    try:
        image, _ = await validate_and_decode_image(file)
        data, english_voice = _ocr.read_text(image)
        voice_svc = VoiceService(lang)
        localized_voice = voice_svc.ocr_description(data.get("extracted_text", "")) if voice_svc.language != "en" else english_voice
        speech_fallback = english_voice if voice_svc.language != "en" else None
        history_id = save_detection_history(user["uid"], "text_reading", data, localized_voice)
        return success_response("text_reading", data, localized_voice, history_id, speech_fallback=speech_fallback)
    except Exception as exc:
        logger.exception("OCR failed")
        return failure_response("text_reading", "PROCESSING_ERROR", str(exc), "Unable to read text. Please try again.")
