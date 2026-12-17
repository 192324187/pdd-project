import logging

from app.core.config import get_settings
from app.services.voice_service import LANGUAGE_NAMES, normalize_language

logger = logging.getLogger(__name__)
_MODEL_CANDIDATES = ("gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.8-flash")


class GeminiSceneService:
    def describe(self, content: bytes, mime_type: str, lang: str = "en") -> dict:
        settings = get_settings()
        if not settings.google_gemini_api_key:
            raise RuntimeError("GOOGLE_GEMINI_API_KEY is not configured")
        from google import genai
        from google.genai import types

        lang_code = normalize_language(lang)
        lang_name = LANGUAGE_NAMES.get(lang_code, "English")
        lang_instruction = (
            f"Respond naturally in {lang_name} using native {lang_name} script."
            if lang_code != "en"
            else "Respond in clear, simple English."
        )
        client = genai.Client(api_key=settings.google_gemini_api_key, http_options={"timeout": 12000})
        prompt = (
            "You are speaking to a visually impaired user looking through a live camera. "
            "First name the main object or item shown in front of the camera (including everyday or small items such as pens, books, hall tickets, phones, bottles, keys, glasses, or food), "
            "then briefly say what it is or what is written/shown on it, and its approximate position (left, center, or right). "
            "Use one or two short, clear, natural sentences. Do not identify people or guess physical measurements. "
            + lang_instruction
        )
        last_exc: Exception | None = None
        for model_name in _MODEL_CANDIDATES:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=[types.Part.from_bytes(data=content, mime_type=mime_type), prompt],
                    config=types.GenerateContentConfig(max_output_tokens=150, temperature=0.2),
                )
                description = (response.text or "").strip()
                if description:
                    return {"description": description, "voice_response": description}
                last_exc = RuntimeError(f"Gemini ({model_name}) returned an empty description")
            except Exception as exc:
                last_exc = exc
                logger.warning("Gemini model %s failed: %s", model_name, exc)
        raise RuntimeError("Scene understanding service failed") from last_exc
