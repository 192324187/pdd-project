import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.firebase import init_firebase
from app.api import auth, object_detection, text_reading, face_recognition, currency_detection
from app.api import scene_understanding, obstacle_detection, navigation, history

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_firebase()

    try:
        object_detection._object_service.load()
    except Exception as exc:
        logger.warning("Object model unavailable: %s", exc)

    try:
        text_reading._ocr.load()
    except Exception as exc:
        logger.warning("OCR unavailable: %s", exc)

    try:
        face_recognition._face.load()
    except Exception as exc:
        logger.warning("Face recognition unavailable: %s", exc)

    try:
        currency_detection._currency.load()
    except Exception as exc:
        logger.info("Currency model not configured: %s", exc)

    logger.info("Backend startup complete")
    yield


settings = get_settings()
app = FastAPI(
    title=settings.app_name,
    description="Privacy-conscious computer vision and voice-assistance backend",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_origin_regex=r"^(https?://(localhost|127\.0\.0\.1|10\.\d+\.\d+\.\d+|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+|192\.168\.\d+\.\d+)(:\d+)?|capacitor://localhost)$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(object_detection.router)
app.include_router(text_reading.router)
app.include_router(face_recognition.router)
app.include_router(currency_detection.router)
app.include_router(scene_understanding.router)
app.include_router(obstacle_detection.router)
app.include_router(navigation.router)
app.include_router(history.router)


@app.get("/api/health")
async def health():
    return {
        "success": True,
        "status": "healthy",
        "service": settings.app_name,
        "environment": settings.app_env,
    }


@app.get("/api/models/status")
async def models_status():
    object_model = Path(settings.object_model_path)
    if not object_model.is_absolute():
        object_model = Path.cwd() / object_model
    currency_model = Path(settings.currency_model_path)
    if not currency_model.is_absolute():
        currency_model = Path.cwd() / currency_model

    return {
        "success": True,
        "models": {
            "object_detection": {
                "loaded": object_detection._object_service.available,
                "model": settings.object_model_path,
            },
            "ocr": {
                "loaded": text_reading._ocr.reader is not None,
                "languages": settings.ocr_languages,
            },
            "currency_detection": {
                "loaded": currency_detection._currency.model is not None,
                "configured": currency_model.exists(),
                "model": settings.currency_model_path,
            },
            "face_recognition": {
                "loaded": face_recognition._face._detector is not None and face_recognition._face._recognizer is not None,
                "available": True,
            },
            "gemini": {"configured": bool(settings.google_gemini_api_key)},
        },
    }
