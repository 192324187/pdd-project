from app.services.obstacle_service import ObstacleService


def test_obstacle_service_center_warning():
    service = ObstacleService()
    result = service.analyze([{ "name": "chair", "confidence": 0.9, "position": "Center" }])
    assert result["obstacles"]
    assert "front" in result["voice_response"]
