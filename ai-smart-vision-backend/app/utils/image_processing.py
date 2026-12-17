import asyncio
import io
import os
import tempfile
from pathlib import Path

import cv2
import numpy as np
from fastapi import HTTPException, UploadFile, status
from PIL import Image, ImageOps

from app.core.config import get_settings


async def validate_and_decode_image(file: UploadFile) -> tuple[np.ndarray, bytes]:
    settings = get_settings()
    if file.content_type not in settings.allowed_image_type_list:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Only JPEG, PNG, and WebP images are accepted")
    content = await file.read()
    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Image exceeds the upload size limit")
    if not content:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Uploaded image is empty")

    try:
        pil_image = Image.open(io.BytesIO(content))
        pil_image.verify()
        pil_image = Image.open(io.BytesIO(content))
        pil_image = ImageOps.exif_transpose(pil_image).convert("RGB")
    except Exception as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid image file") from exc

    image = cv2.cvtColor(np.asarray(pil_image), cv2.COLOR_RGB2BGR)
    return image, content


def resize_image(image: np.ndarray, max_side: int = 1280) -> np.ndarray:
    height, width = image.shape[:2]
    scale = min(1.0, max_side / max(height, width))
    if scale < 1.0:
        return cv2.resize(image, (int(width * scale), int(height * scale)), interpolation=cv2.INTER_AREA)
    return image


def image_position(box, image_width: int) -> str:
    x1, _, x2, _ = box
    center_x = (x1 + x2) / 2
    if center_x < image_width / 3:
        return "Left"
    if center_x > 2 * image_width / 3:
        return "Right"
    return "Center"


def preprocess_for_ocr(image: np.ndarray) -> np.ndarray:
    enlarged = resize_image(image, 1600)
    gray = cv2.cvtColor(enlarged, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    return clahe.apply(gray)


def save_temporary_image(content: bytes, suffix: str = ".jpg") -> str:
    handle = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    handle.write(content)
    handle.flush()
    handle.close()
    return handle.name


def cleanup_temporary_file(path: str | None) -> None:
    if path:
        try:
            os.unlink(path)
        except FileNotFoundError:
            pass
