import logging
from pathlib import Path

import cv2
import numpy as np

from app.core.config import get_settings
from app.utils.image_processing import resize_image, image_position

logger = logging.getLogger(__name__)


def _classify_clothing_color(bgr_crop: np.ndarray) -> str:
    if bgr_crop.size == 0:
        return ""
    hsv = cv2.cvtColor(bgr_crop, cv2.COLOR_BGR2HSV)
    h_mean = float(np.mean(hsv[:, :, 0]))
    s_mean = float(np.mean(hsv[:, :, 1]))
    v_mean = float(np.mean(hsv[:, :, 2]))
    if v_mean < 55:
        return "black"
    if s_mean < 42:
        if v_mean > 190:
            return "white"
        return "gray"
    if h_mean < 10 or h_mean >= 170:
        return "red"
    if h_mean < 22:
        return "orange" if v_mean > 135 else "brown"
    if h_mean < 35:
        return "yellow"
    if h_mean < 82:
        return "green"
    if h_mean < 130:
        return "blue"
    if h_mean < 155:
        return "purple"
    return "pink"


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
        results = self.model.predict(image, conf=0.28, iou=0.45, max_det=15, verbose=False)
        detections = []
        height, width = image.shape[:2]
        frame_area = max(1, height * width)
        for result in results:
            for box in result.boxes:
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().tolist()
                confidence = float(box.conf[0].cpu().numpy())
                class_id = int(box.cls[0].cpu().numpy())
                name = result.names[class_id]
                w_px = max(1, round(x2 - x1))
                h_px = max(1, round(y2 - y1))
                coverage_pct = round((w_px * h_px) / frame_area * 100.0, 1)
                entry = {
                    "name": name,
                    "confidence": round(confidence, 3),
                    "position": image_position((x1, y1, x2, y2), width),
                    "box": [round(x1), round(y1), round(x2), round(y2)],
                    "width_px": w_px,
                    "height_px": h_px,
                    "frame_width": width,
                    "frame_height": height,
                    "coverage_pct": coverage_pct,
                }
                if str(name).lower() == "person" and w_px >= 40 and h_px >= 80:
                    px1, py1, px2, py2 = max(0, int(x1)), max(0, int(y1)), min(width, int(x2)), min(height, int(y2))
                    torso_y1 = py1 + int((py2 - py1) * 0.22)
                    torso_y2 = py1 + int((py2 - py1) * 0.56)
                    lower_y1 = py1 + int((py2 - py1) * 0.56)
                    lower_y2 = py1 + int((py2 - py1) * 0.90)
                    inset_x1 = px1 + int((px2 - px1) * 0.22)
                    inset_x2 = px2 - int((px2 - px1) * 0.22)
                    if inset_x2 > inset_x1 and torso_y2 > torso_y1:
                        top_color = _classify_clothing_color(image[torso_y1:torso_y2, inset_x1:inset_x2])
                        bottom_color = _classify_clothing_color(image[lower_y1:lower_y2, inset_x1:inset_x2]) if lower_y2 > lower_y1 else ""
                        if top_color:
                            entry["clothing"] = f"{top_color} top" + (f" and {bottom_color} bottom" if bottom_color else "")
                detections.append(entry)
        detections.sort(key=lambda item: item["confidence"], reverse=True)
        return detections
