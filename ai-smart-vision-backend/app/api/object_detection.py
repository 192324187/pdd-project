import logging

from fastapi import APIRouter, Depends, File, Query, UploadFile

from app.core.security import get_current_user
from app.services.gemini_service import GeminiSceneService
from app.services.history_service import save_detection_history
from app.services.object_service import ObjectDetectionService
from app.services.voice_service import VoiceService
from app.utils.image_processing import validate_and_decode_image
from app.utils.response_handler import success_response, failure_response

router = APIRouter(prefix="/api/vision", tags=["Vision"])
_object_service = ObjectDetectionService()
_scene_service = GeminiSceneService()
logger = logging.getLogger(__name__)


@router.post("/object-detection")
async def object_detection(
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user),
    record_history: bool = Query(default=True),
    enhanced: bool = Query(default=False),
    lang: str = Query(default="en"),
):
    try:
        image, content = await validate_and_decode_image(file)
        objects = _object_service.detect(image)
        description = None
        if enhanced:
            try:
                description = _scene_service.describe(content, file.content_type, lang=lang)["description"]
            except Exception:
                logger.exception("Enhanced scene description failed")
                return failure_response(
                    "object_detection",
                    "ENHANCED_DESCRIPTION_ERROR",
                    "Enhanced description service is unavailable.",
                    "Enhanced descriptions are unavailable. Turn them off to continue with local detection.",
                )
        english_voice = VoiceService("en").object_description(objects)
        voice = description or VoiceService(lang).object_description(objects)
        speech_fallback = english_voice if VoiceService(lang).language != "en" else None
        data = {"objects": objects, "description": description}
        history_id = save_detection_history(user["uid"], "object_detection", data, voice) if record_history else None
        return success_response("object_detection", data, voice, history_id, speech_fallback=speech_fallback)
    except Exception as exc:
        logger.exception("Object detection failed")
        return failure_response("object_detection", "PROCESSING_ERROR", str(exc), "Unable to detect objects. Please try again.")
