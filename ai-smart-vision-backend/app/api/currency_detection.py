import logging

from fastapi import APIRouter, Depends, File, Query, UploadFile

from app.core.security import get_current_user
from app.services.currency_service import CurrencyDetectionService
from app.services.history_service import save_detection_history
from app.services.voice_service import VoiceService
from app.utils.image_processing import validate_and_decode_image
from app.utils.response_handler import success_response, failure_response

router = APIRouter(prefix="/api/vision", tags=["Vision"])
_currency = CurrencyDetectionService()
logger = logging.getLogger(__name__)


@router.post("/currency-detection")
async def currency_detection(
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user),
    record_history: bool = Query(default=True),
    lang: str = Query(default="en"),
):
    try:
        image, _ = await validate_and_decode_image(file)
        data, english_voice = _currency.detect(image)
        voice_svc = VoiceService(lang)
        voice = voice_svc.currency_description(data.get("denomination")) if voice_svc.language != "en" else english_voice
        speech_fallback = english_voice if voice_svc.language != "en" else None
        history_id = (
            save_detection_history(user["uid"], "currency_detection", data, voice)
            if record_history and data.get("denomination") is not None
            else None
        )
        return success_response("currency_detection", data, voice, history_id, speech_fallback=speech_fallback)
    except Exception as exc:
        logger.exception("Currency detection failed")
        return failure_response("currency_detection", "MODEL_UNAVAILABLE", str(exc), "Currency detection is unavailable. Please try again.")
