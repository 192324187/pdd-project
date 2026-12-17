import logging

from app.services.voice_service import VoiceService

logger = logging.getLogger(__name__)


class ObstacleService:
    OBSTACLE_CLASSES = {
        "person", "chair", "couch", "table", "bench", "bicycle", "motorcycle", "car",
        "bus", "truck", "train", "door", "wall", "pole", "stair", "stairs", "bag",
        "box", "bottle", "dog", "cat",
    }

    def analyze(self, detections: list[dict], lang: str = "en") -> dict:
        obstacles = []
        warnings = []
        positions = []
        for item in detections:
            name = str(item["name"]).lower()
            if name in self.OBSTACLE_CLASSES:
                obstacles.append(item)
                position = item["position"]
                positions.append(position)
                if position == "Center":
                    warnings.append("Obstacle or person detected in front of you. Please slow down and check the path.")
                else:
                    warnings.append(f"Obstacle detected on your {position.lower()}.")
        voice = VoiceService(lang).obstacle_description(positions)
        return {"obstacles": obstacles, "warnings": warnings, "voice_response": voice}
