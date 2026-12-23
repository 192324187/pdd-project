import logging

import httpx
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import get_settings
from app.core.firebase import get_firebase_auth, get_firestore
from app.core.security import get_current_user
from app.models.schemas import GoogleAuthRequest, LoginRequest, PreferencesRequest, ProfileUpdateRequest, RegisterRequest

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
logger = logging.getLogger(__name__)


FIREBASE_ERROR_MESSAGES = {
    "EMAIL_EXISTS": "An account with this email already exists.",
    "EMAIL_NOT_FOUND": "No account was found with this email.",
    "INVALID_PASSWORD": "Incorrect email or password.",
    "INVALID_LOGIN_CREDENTIALS": "Incorrect email or password.",
    "USER_DISABLED": "This account has been disabled.",
    "WEAK_PASSWORD": "Password must be at least 6 characters.",
    "TOO_MANY_ATTEMPTS_TRY_LATER": "Too many attempts. Please try again later.",
    "INVALID_EMAIL": "Please enter a valid email address.",
    "INVALID_IDP_RESPONSE": "Google sign-in token could not be verified.",
    "OPERATION_NOT_ALLOWED": "Google sign-in is not enabled in Firebase Authentication.",
}


async def firebase_identity(operation: str, payload: dict) -> dict:
    settings = get_settings()
    if not settings.firebase_api_key:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "FIREBASE_API_KEY is not configured")
    url = f"https://identitytoolkit.googleapis.com/v1/accounts:{operation}?key={settings.firebase_api_key}"
    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.post(url, json=payload)
    if response.status_code >= 400:
        try:
            raw_message = response.json()["error"]["message"]
            code = raw_message.split(":")[0].strip()
            message = FIREBASE_ERROR_MESSAGES.get(code, raw_message)
        except Exception:
            message = "Authentication request failed"
        raise HTTPException(status.HTTP_401_UNAUTHORIZED if operation == "signInWithPassword" else status.HTTP_400_BAD_REQUEST, message)
    return response.json()


@router.post("/register")
async def register(payload: RegisterRequest):
    result = await firebase_identity("signUp", {
        "email": payload.email,
        "password": payload.password,
        "displayName": payload.display_name or "",
        "returnSecureToken": True,
    })
    db = get_firestore()
    if db is not None:
        try:
            db.collection("users").document(result["localId"]).set({
                "uid": result["localId"], "email": payload.email, "display_name": payload.display_name or "",
            })
        except Exception:
            logger.warning("Firestore profile storage unavailable after account registration")
    return {
        "success": True,
        "uid": result["localId"],
        "email": result.get("email", payload.email),
        "display_name": result.get("displayName", payload.display_name or ""),
        "id_token": result["idToken"],
        "refresh_token": result["refreshToken"],
    }


@router.get("/config")
async def auth_config():
    settings = get_settings()
    project_id = (settings.firebase_project_id or "").strip()
    api_key = (settings.firebase_api_key or "").strip()
    auth_domain = (settings.firebase_auth_domain or "").strip() or (f"{project_id}.firebaseapp.com" if project_id else "")
    return {
        "success": True,
        "firebase_api_key": api_key,
        "firebase_project_id": project_id,
        "firebase_auth_domain": auth_domain,
        "google_enabled": bool(api_key and auth_domain),
    }


@router.post("/google")
async def google_login(payload: GoogleAuthRequest):
    if payload.google_id_token:
        result = await firebase_identity("signInWithIdp", {
            "postBody": f"id_token={payload.google_id_token}&providerId=google.com",
            "requestUri": "http://localhost",
            "returnIdpCredential": True,
            "returnSecureToken": True,
        })
        uid = result["localId"]
        email = result.get("email") or payload.email or ""
        display_name = result.get("displayName") or payload.display_name or ""
        id_token = result["idToken"]
        refresh = result.get("refreshToken", "")
    elif payload.id_token:
        auth = get_firebase_auth()
        if auth is None:
            raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Firebase authentication is not configured")
        try:
            decoded = auth.verify_id_token(payload.id_token)
        except Exception as exc:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired Google sign-in token") from exc
        uid = decoded["uid"]
        email = decoded.get("email") or payload.email or ""
        display_name = decoded.get("name") or payload.display_name or ""
        id_token = payload.id_token
        refresh = payload.refresh_token or ""
    else:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "id_token or google_id_token is required")

    db = get_firestore()
    if db is not None:
        try:
            profile_update = {"uid": uid, "email": email, "provider": "google"}
            if display_name:
                profile_update["display_name"] = display_name
            db.collection("users").document(uid).set(profile_update, merge=True)
        except Exception:
            logger.warning("Firestore profile storage unavailable after Google sign-in")

    return {
        "success": True,
        "uid": uid,
        "email": email,
        "display_name": display_name,
        "id_token": id_token,
        "refresh_token": refresh,
    }


@router.post("/login")
async def login(payload: LoginRequest):
    result = await firebase_identity("signInWithPassword", {"email": payload.email, "password": payload.password, "returnSecureToken": True})
    return {
        "success": True,
        "uid": result["localId"],
        "email": result.get("email", payload.email),
        "display_name": result.get("displayName", ""),
        "id_token": result["idToken"],
        "refresh_token": result["refreshToken"],
    }


@router.post("/refresh")
async def refresh_token(payload: dict):
    token = (payload.get("refresh_token") or "").strip()
    if not token:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "refresh_token is required")
    settings = get_settings()
    if not settings.firebase_api_key:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "FIREBASE_API_KEY is not configured")
    url = f"https://securetoken.googleapis.com/v1/token?key={settings.firebase_api_key}"
    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.post(url, data={"grant_type": "refresh_token", "refresh_token": token})
    if response.status_code >= 400:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session expired. Please sign in again.")
    data = response.json()
    return {
        "success": True,
        "uid": data.get("user_id", ""),
        "id_token": data["id_token"],
        "refresh_token": data["refresh_token"],
    }


@router.post("/logout")
async def logout(user: dict = Depends(get_current_user)):
    auth = get_firebase_auth()
    if auth is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Firebase authentication is not configured")
    auth.revoke_refresh_tokens(user["uid"])
    return {"success": True, "message": "Logged out"}


@router.get("/profile")
async def profile(user: dict = Depends(get_current_user)):
    db = get_firestore()
    record = None
    if db is not None:
        try:
            doc = db.collection("users").document(user["uid"]).get()
            if doc.exists:
                record = doc.to_dict()
        except Exception:
            logger.warning("Firestore profile lookup unavailable for user %s", user["uid"])
    auth = get_firebase_auth()
    firebase_user = auth.get_user(user["uid"]) if auth is not None else None
    profile_data = record or {}
    if firebase_user is not None:
        profile_data = {
            **profile_data,
            "display_name": profile_data.get("display_name") or firebase_user.display_name or "",
        }
    return {
        "success": True,
        "uid": user["uid"],
        "email": user.get("email") or (firebase_user.email if firebase_user else ""),
        "profile": profile_data,
    }


@router.put("/profile")
async def update_profile(payload: ProfileUpdateRequest, user: dict = Depends(get_current_user)):
    auth = get_firebase_auth()
    if auth is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Firebase authentication is not configured")
    auth.update_user(user["uid"], display_name=payload.display_name or "")
    db = get_firestore()
    if db is not None:
        try:
            db.collection("users").document(user["uid"]).set({"display_name": payload.display_name or ""}, merge=True)
        except Exception:
            logger.warning("Firestore profile update unavailable for user %s", user["uid"])
    return {"success": True, "message": "Profile updated"}


@router.get("/preferences")
async def get_preferences(user: dict = Depends(get_current_user)):
    db = get_firestore()
    if db is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Firestore is unavailable")
    try:
        doc = db.collection("user_preferences").document(user["uid"]).get()
        return {"success": True, "preferences": doc.to_dict() if doc.exists else {"language": "en", "voice_enabled": True, "speech_rate": 1.0}}
    except Exception as exc:
        logger.exception("Preferences lookup failed")
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Preferences storage is unavailable") from exc


@router.put("/preferences")
async def update_preferences(payload: PreferencesRequest, user: dict = Depends(get_current_user)):
    db = get_firestore()
    if db is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Firestore is unavailable")
    try:
        db.collection("user_preferences").document(user["uid"]).set(payload.model_dump(exclude_none=True), merge=True)
        return {"success": True, "message": "Preferences updated"}
    except Exception as exc:
        logger.exception("Preferences update failed")
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Preferences storage is unavailable") from exc


@router.post("/password-reset")
async def password_reset(payload: dict):
    email = payload.get("email")
    if not email:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "email is required")
    settings = get_settings()
    if not settings.firebase_api_key:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "FIREBASE_API_KEY is not configured")
    url = f"https://identitytoolkit.googleapis.com/v1/accounts:sendOobCode?key={settings.firebase_api_key}"
    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.post(url, json={"requestType": "PASSWORD_RESET", "email": email})
    if response.status_code >= 400:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Password reset request failed")
    return {"success": True, "message": "Password reset email sent if the account exists"}
