import logging

from fastapi import APIRouter, Depends, File, Query, UploadFile

from app.core.security import get_current_user
from app.services.gemini_service import GeminiSceneService
from app.services.history_service import save_detection_history
from app.services.object_service import ObjectDetectionService
from app.services.ocr_service import get_ocr_service
from app.services.voice_service import VoiceService
from app.utils.image_processing import resize_image, validate_and_decode_image
from app.utils.response_handler import success_response, failure_response

router = APIRouter(prefix="/api/vision", tags=["Vision"])
_object_service = ObjectDetectionService()
_scene_service = GeminiSceneService()
logger = logging.getLogger(__name__)

_SCREEN_CLASSES = {"laptop", "tv", "cell phone", "book"}


def _read_object_screen_text(image, obj: dict) -> str:
    box = obj.get("box")
    if not box or len(box) != 4:
        return ""
    height, width = image.shape[:2]
    frame_w = int(obj.get("frame_width") or width)
    frame_h = int(obj.get("frame_height") or height)
    scale_x = width / max(1, frame_w)
    scale_y = height / max(1, frame_h)
    x1 = max(0, int(box[0] * scale_x))
    y1 = max(0, int(box[1] * scale_y))
    x2 = min(width, int(box[2] * scale_x))
    y2 = min(height, int(box[3] * scale_y))
    if (x2 - x1) < 60 or (y2 - y1) < 40:
        return ""
    crop = resize_image(image[y1:y2, x1:x2], 960)
    try:
        data, _ = get_ocr_service().read_text(crop)
        raw = " ".join(str(data.get("extracted_text") or "").split())
        if len(raw) >= 4:
            return raw[:180]
    except Exception as exc:
        logger.debug("Screen crop OCR skipped: %s", exc)
    return ""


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
        for obj in objects[:3]:
            if str(obj.get("name", "")).lower() in _SCREEN_CLASSES and float(obj.get("coverage_pct") or 0) >= 4.0:
                screen_text = _read_object_screen_text(image, obj)
                if screen_text:
                    obj["screen_text"] = screen_text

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

        local_voice = VoiceService(lang).object_description(objects)
        english_voice = VoiceService("en").object_description(objects)
        if description:
            if objects:
                top = objects[0]
                dims = f"{top.get('width_px')} by {top.get('height_px')} pixels ({top.get('coverage_pct')}% of view)"
                voice = f"{description} Measured {top['name']}: {dims}."
            else:
                voice = description
            description = voice
        else:
            voice = local_voice

        speech_fallback = english_voice if VoiceService(lang).language != "en" else None
        data = {"objects": objects, "description": description}
        history_id = save_detection_history(user["uid"], "object_detection", data, voice) if record_history else None
        return success_response("object_detection", data, voice, history_id, speech_fallback=speech_fallback)
    except Exception as exc:
        logger.exception("Object detection failed")
        return failure_response("object_detection", "PROCESSING_ERROR", str(exc), "Unable to detect objects. Please try again.")
