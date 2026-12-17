import logging
from pathlib import Path

import cv2

from app.core.config import get_settings
from app.utils.image_processing import resize_image, image_position

logger = logging.getLogger(__name__)


class ObjectDetectionService:
    def __init__(self):
        self.model = None
        self.available = False

    def load(self) -> None:
        if self.model is not None:
            return
        try:
            from ultralytics import YOLO
            settings = get_settings()
            path = Path(settings.object_model_path)
            if not path.is_absolute():
                path = Path.cwd() / path
            model_name = str(path if path.exists() else "yolov8n.pt")
            self.model = YOLO(model_name)
            self.available = True
            logger.info("Object detection model loaded: %s", model_name)
        except Exception as exc:
            logger.warning("Object detection model unavailable: %s", exc)

    def detect(self, image):
        self.load()
        if not self.available:
            raise RuntimeError("Object detection model is unavailable")
        image = resize_image(image, 1280)
        results = self.model.predict(image, conf=0.35, iou=0.45, verbose=False)
        detections = []
        height, width = image.shape[:2]
        for result in results:
            for box in result.boxes:
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().tolist()
                confidence = float(box.conf[0].cpu().numpy())
                class_id = int(box.cls[0].cpu().numpy())
                name = result.names[class_id]
                detections.append({
                    "name": name,
                    "confidence": round(confidence, 3),
                    "position": image_position((x1, y1, x2, y2), width),
                    "box": [round(x1), round(y1), round(x2), round(y2)],
                    "width_px": round(x2 - x1),
                    "height_px": round(y2 - y1),
                })
        detections.sort(key=lambda item: item["confidence"], reverse=True)
        return detections
