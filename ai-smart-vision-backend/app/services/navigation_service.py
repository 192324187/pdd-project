from app.services.voice_service import VoiceService

_OBSTACLE_CLASSES = {
    "person", "chair", "couch", "table", "dining table", "bench", "bed",
    "potted plant", "tv", "laptop", "backpack", "suitcase", "handbag",
    "car", "bus", "truck", "motorcycle", "bicycle", "wall", "pole",
    "stairs", "stair", "refrigerator", "oven", "sink", "toilet",
    "stop sign", "fire hydrant", "dog", "cat", "bottle",
}


class NavigationService:
    def analyze(self, detections: list[dict], lang: str = "en") -> dict:
        left = [d for d in detections if d["position"] == "Left"]
        center = [d for d in detections if d["position"] == "Center"]
        right = [d for d in detections if d["position"] == "Right"]

        center_obstacles = [d for d in center if str(d["name"]).lower() in _OBSTACLE_CLASSES]
        right_obstacles = [d for d in right if str(d["name"]).lower() in _OBSTACLE_CLASSES]
        left_obstacles = [d for d in left if str(d["name"]).lower() in _OBSTACLE_CLASSES]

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
        if VoiceService(lang).language == "en" and center_obstacles:
            primary = center_obstacles[0]
            name = primary["name"]
            cov = primary.get("coverage_pct")
            dist_hint = " right in front of you" if cov and float(cov) >= 22 else " ahead in your center path"
            clear_hint = (
                "Right side looks clearer." if msg_key == "right"
                else "Left side looks clearer." if msg_key == "left"
                else "Please stop and check carefully."
            )
            guidance = f"A {name} is{dist_hint}. {clear_hint}"

        return {
            "direction": direction,
            "guidance": guidance,
            "left_obstacles": len(left_obstacles),
            "center_obstacles": len(center_obstacles),
            "right_obstacles": len(right_obstacles),
        }
