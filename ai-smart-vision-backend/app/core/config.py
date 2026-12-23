from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    app_name: str = "AI Smart Vision Assistant"
    app_env: str = "development"
    debug: bool = True
    cors_origins: str = "*"
    max_upload_mb: int = 10
    allowed_image_types: str = "image/jpeg,image/png,image/webp"

    firebase_project_id: str = ""
    firebase_api_key: str = ""
    firebase_auth_domain: str = ""
    firebase_credentials_path: str = ""
    google_gemini_api_key: str = ""

    object_model_path: str = "trained_models/object_detection/yolov8n.pt"
    currency_model_path: str = "trained_models/currency_detection/best.pt"
    face_tolerance: float = 0.55
    ocr_languages: str = "en"

    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", extra="ignore")

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()] or ["*"]

    @property
    def allowed_image_type_list(self) -> set[str]:
        return {item.strip() for item in self.allowed_image_types.split(",") if item.strip()}


@lru_cache
def get_settings() -> Settings:
    return Settings()
