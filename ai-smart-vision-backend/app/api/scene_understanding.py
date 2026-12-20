import logging

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status

from app.core.security import get_current_user
from app.services.gemini_service import GeminiSceneService
from app.services.history_service import save_detection_history
from app.services.voice_service import VoiceService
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


@router.post("/ask-gemini")
async def ask_gemini(
    question: str = Form(...),
    context: str = Form("general"),
    lang: str = Form("en"),
    file: UploadFile | None = File(None),
    user: dict = Depends(get_current_user),
):
    cleaned = question.strip()
    if not cleaned:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "question is required")
    try:
        content: bytes | None = None
        mime_type: str | None = None
        if file is not None:
            _, content = await validate_and_decode_image(file)
            mime_type = getattr(file, "content_type", None) or "image/jpeg"

        answer = _scene.ask_question(cleaned, context=context, content=content, mime_type=mime_type, lang=lang)
        speech_fallback = (
            _scene.ask_question(cleaned, context=context, content=content, mime_type=mime_type, lang="en")
            if VoiceService(lang).language != "en"
            else None
        )
        data = {"question": cleaned, "answer": answer, "context": context}
        history_id = save_detection_history(user["uid"], "gemini_chat", data, answer)
        return success_response("gemini_chat", data, answer, history_id, speech_fallback=speech_fallback)
    except Exception as exc:
        logger.exception("Gemini chat failed")
        return failure_response("gemini_chat", "GEMINI_CHAT_ERROR", str(exc), "Unable to get an answer from Gemini right now.")
