import logging

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from app.core.config import get_settings
from app.core.security import get_current_user
from app.services.face_service import FaceRecognitionService
from app.services.gemini_service import GeminiSceneService
from app.services.history_service import save_detection_history
from app.services.voice_service import VoiceService
from app.utils.image_processing import validate_and_decode_image
from app.utils.response_handler import success_response, failure_response

router = APIRouter(prefix="/api/vision", tags=["Vision"])
_face = FaceRecognitionService()
_gemini = GeminiSceneService()
logger = logging.getLogger(__name__)


@router.get("/faces")
async def list_faces(user: dict = Depends(get_current_user)):
    try:
        return {"success": True, "faces": _face.list_profiles(user["uid"])}
    except Exception as exc:
        logger.exception("Face profile lookup failed")
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Face profile storage is unavailable") from exc


@router.post("/face-recognition")
async def face_recognition(
    file: UploadFile = File(...),
    consent_confirmed: bool = Form(False),
    lang: str = Form("en"),
    user: dict = Depends(get_current_user),
):
    if not consent_confirmed:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Explicit face-recognition consent is required")
    try:
        image, content = await validate_and_decode_image(file)
        result = _face.recognize(user["uid"], image)
        matched = result.get("matched_names") or []
        english_voice = VoiceService("en").face_description(result["identity"], result["status"], matched)
        voice_svc = VoiceService(lang)
        voice = voice_svc.face_description(result["identity"], result["status"], matched)

        if result["status"] != "No Face" and file is not None and get_settings().google_gemini_api_key:
            try:
                mime_type = getattr(file, "content_type", None) or "image/jpeg"
                expr = _gemini.analyze_face_expression(content, mime_type, lang=lang)
                expression_word = expr.get("expression") or result.get("expression") or "neutral"
                body_action = expr.get("body_action") or ""
                spoken_phrase = expr.get("spoken_phrase") or f"The face is {expression_word}."
                action_hint = expr.get("action_hint") or ""
                result["expression"] = expression_word
                result["body_action"] = body_action
                result["action_guidance"] = action_hint
                extra = " ".join(part for part in (spoken_phrase, action_hint) if part).strip()
                if extra:
                    voice = f"{voice} {extra}".strip()
                    if voice_svc.language != "en":
                        action_part = f" Action: {body_action}." if body_action else ""
                        english_voice = f"{english_voice} The face is {expression_word}.{action_part}"
            except Exception as exc:
                logger.warning("Gemini face expression check skipped: %s", exc)
        elif result["status"] != "No Face" and result.get("expression") == "smiling":
            voice = f"{voice} The face is smiling. Say hello warmly."
            english_voice = f"{english_voice} The face is smiling. Say hello warmly."

        speech_fallback = english_voice if voice_svc.language != "en" else None
        history_id = save_detection_history(user["uid"], "face_recognition", result, voice) if result["status"] != "No Face" else ""
        return success_response("face_recognition", result, voice, history_id, speech_fallback=speech_fallback)
    except Exception as exc:
        logger.exception("Face recognition failed")
        return failure_response("face_recognition", "PROCESSING_ERROR", str(exc), "Unable to recognize the face. Please try again.")


@router.post("/enroll-face")
async def enroll_face(
    display_name: str = Form(...),
    consent_confirmed: bool = Form(...),
    recognition_consent: bool = Form(False),
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user),
):
    if not recognition_consent:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Face-recognition consent is required")
    if not consent_confirmed:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Explicit consent is required to enroll a face")
    if not display_name.strip():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "display_name is required")
    try:
        image, _ = await validate_and_decode_image(file)
        result = _face.enroll(user["uid"], display_name.strip(), image)
        return success_response("face_recognition", result, "Face profile registered with consent.")
    except Exception as exc:
        logger.exception("Face enrollment failed")
        msg = str(exc) if "no face" in str(exc).lower() else "Unable to enroll the face. Please try again."
        return failure_response("face_recognition", "PROCESSING_ERROR", str(exc), msg)


@router.delete("/delete-face/{face_id}")
async def delete_face(face_id: str, user: dict = Depends(get_current_user)):
    try:
        deleted = _face.delete(user["uid"], face_id)
        if not deleted:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Face profile not found")
        return success_response("face_recognition", {"face_id": face_id, "deleted": True}, "Face profile deleted.")
    except PermissionError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Face deletion failed")
        return failure_response("face_recognition", "DATABASE_ERROR", str(exc), "Unable to delete the face profile.")
