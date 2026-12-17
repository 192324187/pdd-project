import logging

from fastapi import APIRouter, Depends, File, Query, UploadFile

from app.core.security import get_current_user
from app.services.history_service import save_detection_history
from app.services.navigation_service import NavigationService
from app.services.object_service import ObjectDetectionService
from app.services.voice_service import VoiceService
from app.utils.image_processing import validate_and_decode_image
from app.utils.response_handler import success_response, failure_response

router = APIRouter(prefix="/api/vision", tags=["Vision"])
_object = ObjectDetectionService()
_navigation = NavigationService()
logger = logging.getLogger(__name__)


@router.post("/navigation")
async def navigation(
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user),
    record_history: bool = Query(default=True),
    lang: str = Query(default="en"),
):
    try:
        image, _ = await validate_and_decode_image(file)
        detections = _object.detect(image)
        result = _navigation.analyze(detections, lang=lang)
        voice = result["guidance"]
        speech_fallback = _navigation.analyze(detections, lang="en")["guidance"] if VoiceService(lang).language != "en" else None
        history_id = save_detection_history(user["uid"], "navigation", result, voice) if record_history else None
        return success_response("navigation", result, voice, history_id, speech_fallback=speech_fallback)
    except Exception as exc:
        logger.exception("Navigation assistance failed")
        return failure_response("navigation", "PROCESSING_ERROR", str(exc), "Unable to analyze the visible pathway. Please try again.")
