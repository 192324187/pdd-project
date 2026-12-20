import logging

from fastapi import APIRouter, Depends, File, Query, UploadFile

from app.core.config import get_settings
from app.core.security import get_current_user
from app.services.currency_service import CurrencyDetectionService
from app.services.gemini_service import GeminiSceneService
from app.services.history_service import save_detection_history
from app.services.voice_service import VoiceService
from app.utils.image_processing import validate_and_decode_image
from app.utils.response_handler import success_response, failure_response

router = APIRouter(prefix="/api/vision", tags=["Vision"])
_currency = CurrencyDetectionService()
_gemini = GeminiSceneService()
logger = logging.getLogger(__name__)


@router.post("/currency-detection")
async def currency_detection(
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user),
    record_history: bool = Query(default=True),
    lang: str = Query(default="en"),
):
    try:
        image, content = await validate_and_decode_image(file)
        data, english_voice = _currency.detect(image)
        voice_svc = VoiceService(lang)
        voice = (
            voice_svc.currency_description(
                data.get("denomination"),
                str(data.get("currency") or "INR"),
                data.get("currency_name"),
                data.get("country"),
            )
            if voice_svc.language != "en"
            else english_voice
        )

        if data.get("denomination") is None and hasattr(image, "shape"):
            ocr_match = _currency.detect_international_ocr(image, lang=lang)
            if ocr_match is not None:
                data, voice = ocr_match
                english_voice = VoiceService("en").currency_description(
                    data.get("denomination"),
                    str(data.get("currency") or "INR"),
                    data.get("currency_name"),
                    data.get("country"),
                )
            elif get_settings().google_gemini_api_key:
                try:
                    mime_type = getattr(file, "content_type", None) or "image/jpeg"
                    gem = _gemini.identify_currency(content, mime_type, lang=lang)
                    if gem.get("is_money") and gem.get("amount") is not None:
                        code = str(gem.get("currency_code") or "USD").upper()
                        cname = str(gem.get("currency_name") or code)
                        country = str(gem.get("country") or "")
                        amount = gem.get("amount")
                        data = {
                            "currency": code,
                            "currency_name": cname,
                            "country": country or None,
                            "denomination": amount,
                            "status": "Detected",
                            "confidence": 0.9,
                        }
                        voice = gem.get("voice_message") or voice_svc.currency_description(amount, code, cname, country or None)
                        english_voice = VoiceService("en").currency_description(amount, code, cname, country or None)
                except Exception as exc:
                    logger.warning("Gemini global currency fallback skipped: %s", exc)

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
