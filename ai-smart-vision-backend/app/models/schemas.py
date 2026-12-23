from typing import Optional
from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: Optional[str] = Field(default=None, max_length=100)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class GoogleAuthRequest(BaseModel):
    id_token: Optional[str] = None
    google_id_token: Optional[str] = None
    refresh_token: Optional[str] = None
    display_name: Optional[str] = Field(default=None, max_length=100)
    email: Optional[EmailStr] = None


class ProfileUpdateRequest(BaseModel):
    display_name: Optional[str] = Field(default=None, max_length=100)


class PreferencesRequest(BaseModel):
    language: Optional[str] = Field(default="en", max_length=10)
    voice_enabled: Optional[bool] = True
    speech_rate: Optional[float] = Field(default=1.0, ge=0.5, le=2.0)


class StandardResponse(BaseModel):
    success: bool
    module: str
    data: Optional[dict] = None
    voice_response: str
    error: Optional[dict] = None
    history_id: Optional[str] = None
