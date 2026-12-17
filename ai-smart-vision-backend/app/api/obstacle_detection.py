import logging

from fastapi import APIRouter, Depends, File, Query, UploadFile

from app.core.security import get_current_user
from app.services.history_service import save_detection_history
from app.services.object_service import ObjectDetectionService
from app.services.obstacle_service import ObstacleService
from app.services.voice_service import VoiceService
from app.utils.image_processing import validate_and_decode_image
from app.utils.response_handler import success_response, failure_response

router = APIRouter(prefix="/api/vision", tags=["Vision"])
_object = ObjectDetectionService()
_obstacle = ObstacleService()
logger = logging.getLogger(__name__)


@router.post("/obstacle-detection")
async def obstacle_detection(
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user),
    lang: str = Query(default="en"),
):
    try:
        image, _ = await validate_and_decode_image(file)
        detections = _object.detect(image)
        result = _obstacle.analyze(detections, lang=lang)
        voice = result["voice_response"]
        speech_fallback = _obstacle.analyze(detections, lang="en")["voice_response"] if VoiceService(lang).language != "en" else None
        history_id = save_detection_history(user["uid"], "obstacle_detection", result, voice)
        return success_response("obstacle_detection", result, voice, history_id, speech_fallback=speech_fallback)
    except Exception as exc:
        logger.exception("Obstacle detection failed")
        return failure_response("obstacle_detection", "PROCESSING_ERROR", str(exc), "Unable to check for obstacles. Please try again.")
