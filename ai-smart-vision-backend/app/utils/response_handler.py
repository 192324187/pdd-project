from typing import Any, Optional


def success_response(
    module: str,
    data: Any,
    voice_response: str,
    history_id: Optional[str] = None,
    speech_fallback: Optional[str] = None,
) -> dict:
    response = {
        "success": True,
        "module": module,
        "data": data,
        "voice_response": voice_response,
        "error": None,
    }
    if history_id is not None:
        response["history_id"] = history_id
    if speech_fallback is not None:
        response["speech_fallback"] = speech_fallback
    return response


def failure_response(module: str, code: str, message: str, voice_response: Optional[str] = None) -> dict:
    return {
        "success": False,
        "module": module,
        "data": None,
        "voice_response": voice_response or "Unable to process the request. Please try again.",
        "error": {"code": code, "message": message},
    }
