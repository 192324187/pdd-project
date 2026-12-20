import json
import logging
import re

from app.core.config import get_settings
from app.services.voice_service import LANGUAGE_NAMES, normalize_language

logger = logging.getLogger(__name__)
_MODEL_CANDIDATES = ("gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.1-flash-lite", "gemini-3.8-flash")


class GeminiSceneService:
    def _generate(
        self,
        content: bytes | None,
        mime_type: str | None,
        prompt: str,
        max_tokens: int = 240,
        json_mode: bool = False,
    ) -> str:
        settings = get_settings()
        if not settings.google_gemini_api_key:
            raise RuntimeError("GOOGLE_GEMINI_API_KEY is not configured")
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=settings.google_gemini_api_key, http_options={"timeout": 12000})
        cfg_kwargs = {"max_output_tokens": max_tokens, "temperature": 0.15}
        if json_mode:
            cfg_kwargs["response_mime_type"] = "application/json"

        parts: list = []
        if content:
            parts.append(types.Part.from_bytes(data=content, mime_type=mime_type or "image/jpeg"))
        parts.append(prompt)

        last_exc: Exception | None = None
        for model_name in _MODEL_CANDIDATES:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=parts,
                    config=types.GenerateContentConfig(**cfg_kwargs),
                )
                text = (response.text or "").strip()
                if text:
                    return text
                last_exc = RuntimeError(f"Gemini ({model_name}) returned an empty response")
            except Exception as exc:
                last_exc = exc
                logger.warning("Gemini model %s failed: %s", model_name, exc)
        raise RuntimeError("Scene understanding service failed") from last_exc

    def describe(self, content: bytes, mime_type: str, lang: str = "en") -> dict:
        lang_code = normalize_language(lang)
        lang_name = LANGUAGE_NAMES.get(lang_code, "English")
        lang_instruction = (
            f"Respond naturally in {lang_name} using native {lang_name} script."
            if lang_code != "en"
            else "Respond in clear, simple English."
        )
        prompt = (
            "You are speaking to a visually impaired user through a live camera. Give accurate, real observations only (never invent unseen details). "
            "1) Name every clear object in view (such as smartphone, laptop, watch, glasses, cap, bag, pen, book, bottle, or chair) and its position (left, center, right). "
            "2) If a person is visible, scan their entire visible body and describe: what objects they are wearing or holding on their body, exact clothing colors and style (for example: dark blue shirt, black pants, white sneakers, glasses, silver watch), any hand movement/gesture, and an approximate visual height range if their full body is visible (explicitly stating 'estimated height' or 'upper body only visible' if cropped). "
            "3) If a laptop, monitor, TV, smartphone, book, or paper is visible, clearly read and explain the content shown on the screen or page. "
            "Keep your response to 2 to 4 clear, natural spoken sentences. "
            + lang_instruction
        )
        description = self._generate(content, mime_type, prompt, max_tokens=260)
        return {"description": description, "voice_response": description}

    def identify_currency(self, content: bytes, mime_type: str, lang: str = "en") -> dict:
        lang_code = normalize_language(lang)
        lang_name = LANGUAGE_NAMES.get(lang_code, "English")
        prompt = (
            "Inspect this image strictly for real physical currency (banknotes or coins from ANY country in the world: India INR, USA USD, Euro EUR, UK GBP, UAE AED, Saudi Riyal SAR, Japan JPY, Singapore SGD, Australia AUD, Canada CAD, Nepal NPR, Bangladesh BDT, etc.). "
            "Do NOT classify exam hall tickets, ID cards, college papers, receipts, textbooks, phones, or random objects as money. "
            "Respond strictly as JSON with keys: "
            "{\"is_money\": boolean, \"amount\": number or null, \"currency_code\": string or null, \"currency_name\": string or null, \"country\": string or null, \"voice_message\": string}. "
            f"In voice_message, write one clear spoken sentence in {lang_name} stating the amount, currency name, and country if money is visible (e.g., 'This is a 20 US Dollar bill from the United States.' or 'This is a 500 Indian Rupee note.'), or say 'Not money. No currency note was detected.' in {lang_name} if it is not money."
        )
        raw = self._generate(content, mime_type, prompt, max_tokens=200, json_mode=True)
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        parsed = json.loads(match.group(0) if match else raw)
        return {
            "is_money": bool(parsed.get("is_money", False)),
            "amount": parsed.get("amount"),
            "currency_code": parsed.get("currency_code"),
            "currency_name": parsed.get("currency_name"),
            "country": parsed.get("country"),
            "voice_message": str(parsed.get("voice_message") or "").strip(),
        }

    def describe_navigation(self, content: bytes, mime_type: str, lang: str = "en") -> str:
        lang_code = normalize_language(lang)
        lang_name = LANGUAGE_NAMES.get(lang_code, "English")
        prompt = (
            "You are a real-time walking navigation assistant for a blind user holding a camera forward. "
            "In 1 short, direct sentence, state the exact obstacle or path ahead (open corridor, wall, closed door, stairs going up/down, table, chair, vehicle, or person) and which direction is safest (left, right, straight, or stop). "
            f"Respond naturally in {lang_name}."
        )
        return self._generate(content, mime_type, prompt, max_tokens=90)

    def analyze_face_expression(self, content: bytes, mime_type: str, lang: str = "en") -> dict:
        lang_code = normalize_language(lang)
        lang_name = LANGUAGE_NAMES.get(lang_code, "English")
        prompt = (
            "Inspect the main visible person's face AND full visible body/hands cleanly (do NOT guess their identity/name). "
            "1) Classify facial expression into: smiling, crying, sad, angry, surprised, fearful, sleepy, speaking, or neutral. "
            "2) Describe what the person and their hands/body are doing right now (for example: 'waving their right hand', 'holding a mobile phone', 'typing on a laptop', 'sitting calmly', 'standing and looking ahead', 'walking', 'raising both hands'). "
            "3) Give one brief helpful suggestion on what the blind user should do next. "
            "Respond strictly as JSON with keys: "
            "{\"expression\": string, \"body_action\": string, \"spoken_phrase\": string, \"action_hint\": string}. "
            f"In spoken_phrase (in {lang_name}), concisely state both face expression and body action (e.g., 'The face is smiling and they are waving their right hand.' or 'The face is crying while sitting down.'). "
            f"In action_hint (in {lang_name}), give brief clear advice on what to do (e.g., 'Ask gently if they need comfort or help.', 'Say hello back warmly.', 'Stay calm and give them space.')."
        )
        raw = self._generate(content, mime_type, prompt, max_tokens=220, json_mode=True)
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        parsed = json.loads(match.group(0) if match else raw)
        return {
            "expression": str(parsed.get("expression") or "neutral").strip().lower(),
            "body_action": str(parsed.get("body_action") or "").strip(),
            "spoken_phrase": str(parsed.get("spoken_phrase") or "").strip(),
            "action_hint": str(parsed.get("action_hint") or "").strip(),
        }

    def ask_question(
        self,
        question: str,
        context: str = "general",
        content: bytes | None = None,
        mime_type: str | None = None,
        lang: str = "en",
    ) -> str:
        lang_code = normalize_language(lang)
        lang_name = LANGUAGE_NAMES.get(lang_code, "English")
        lang_instruction = (
            f"Respond clearly in {lang_name} using native {lang_name} script."
            if lang_code != "en"
            else "Respond in clear, direct English."
        )
        visual_note = (
            "A live camera image is attached. Base your answer directly on what is clearly visible in the image plus accurate factual knowledge. If something requested is not clearly visible in the image, state that honestly instead of guessing."
            if content
            else "No camera image is attached right now. Answer the user's question directly and accurately in plain spoken words."
        )
        prompt = (
            f"You are Smart Vision powered by Gemini, assisting a user inside the '{context}' feature. "
            f"{visual_note} "
            f"User question: {question.strip()} "
            "Keep your reply concise, helpful, and natural to read aloud (1 to 4 sentences). "
            + lang_instruction
        )
        return self._generate(content, mime_type, prompt, max_tokens=320)
