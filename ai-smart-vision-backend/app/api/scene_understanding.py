import logging

from fastapi import APIRouter, Depends, File, Query, UploadFile

from app.core.security import get_current_user
from app.services.gemini_service import GeminiSceneService
from app.services.history_service import save_detection_history
from app.utils.image_processing import validate_and_decode_image
from app.utils.response_handler import success_response, failure_response

router = APIRouter(prefix="/api/vision", tags=["Vision"])
_scene = GeminiSceneService()
logger = logging.getLogger(__name__)


@router.post("/scene-understanding")
async def scene_understanding(
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user),
    lang: str = Query(default="en"),
):
    try:
        _, content = await validate_and_decode_image(file)
        result = _scene.describe(content, file.content_type, lang=lang)
        voice = result["voice_response"]
        history_id = save_detection_history(user["uid"], "scene_understanding", result, voice)
        return success_response("scene_understanding", result, voice, history_id)
    except Exception as exc:
        logger.exception("Scene understanding failed")
        return failure_response("scene_understanding", "SCENE_SERVICE_ERROR", str(exc), "Unable to understand the scene. Please try again.")
