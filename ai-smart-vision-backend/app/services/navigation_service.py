from app.services.voice_service import VoiceService


class NavigationService:
    def analyze(self, detections: list[dict], lang: str = "en") -> dict:
        left = [d for d in detections if d["position"] == "Left"]
        center = [d for d in detections if d["position"] == "Center"]
        right = [d for d in detections if d["position"] == "Right"]

        obstacle_names = {"person", "chair", "table", "couch", "car", "bus", "truck", "wall", "pole", "stairs", "stair", "bicycle"}
        center_obstacles = [d for d in center if str(d["name"]).lower() in obstacle_names]
        right_obstacles = [d for d in right if str(d["name"]).lower() in obstacle_names]
        left_obstacles = [d for d in left if str(d["name"]).lower() in obstacle_names]

        if center_obstacles:
            if not right_obstacles:
                msg_key = "right"
            elif not left_obstacles:
                msg_key = "left"
            else:
                msg_key = "stop"
            direction = "stop_or_check"
        elif len(center) >= 2:
            msg_key = "careful"
            direction = "careful"
        else:
            msg_key = "ahead"
            direction = "ahead"

        guidance = VoiceService(lang).navigation_description(msg_key)
        return {
            "direction": direction,
            "guidance": guidance,
            "left_obstacles": len(left_obstacles),
            "center_obstacles": len(center_obstacles),
            "right_obstacles": len(right_obstacles),
        }
