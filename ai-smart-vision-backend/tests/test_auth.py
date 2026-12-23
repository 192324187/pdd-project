import asyncio

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_profile_requires_firebase_token():
    response = client.get("/api/auth/profile")
    assert response.status_code == 401


def test_register_validates_password_length():
    response = client.post("/api/auth/register", json={"email": "test@example.com", "password": "short"})
    assert response.status_code == 422


def test_refresh_requires_refresh_token():
    response = client.post("/api/auth/refresh", json={})
    assert response.status_code == 400


def test_firebase_error_message_is_friendly(monkeypatch):
    from fastapi import HTTPException
    from app.api import auth as auth_api

    class FakeResponse:
        status_code = 400

        def json(self):
            return {"error": {"message": "EMAIL_EXISTS"}}

    class FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return False

        async def post(self, *_args, **_kwargs):
            return FakeResponse()

    from types import SimpleNamespace
    monkeypatch.setattr(auth_api, "get_settings", lambda: SimpleNamespace(firebase_api_key="test-api-key"))
    monkeypatch.setattr(auth_api.httpx, "AsyncClient", lambda timeout=15.0: FakeClient())
    import asyncio
    try:
        asyncio.run(auth_api.firebase_identity("signUp", {}))
    except HTTPException as exc:
        assert exc.status_code == 400
        assert "already exists" in exc.detail.lower()
    else:
        raise AssertionError("Expected HTTPException")


def test_register_returns_authenticated_firebase_identity(monkeypatch):
    from app.api import auth as auth_api
    from app.models.schemas import RegisterRequest

    async def create_identity(operation, payload):
        assert operation == "signUp"
        assert payload["displayName"] == "Vision User"
        return {
            "localId": "user-123",
            "email": "vision@example.com",
            "displayName": "Vision User",
            "idToken": "id-token",
            "refreshToken": "refresh-token",
        }

    monkeypatch.setattr(auth_api, "firebase_identity", create_identity)
    monkeypatch.setattr(auth_api, "get_firestore", lambda: None)

    result = asyncio.run(auth_api.register(RegisterRequest(
        email="vision@example.com",
        password="long-enough-password",
        display_name="Vision User",
    )))

    assert result["uid"] == "user-123"
    assert result["id_token"] == "id-token"
    assert result["refresh_token"] == "refresh-token"


def test_login_returns_authenticated_firebase_identity(monkeypatch):
    from app.api import auth as auth_api
    from app.models.schemas import LoginRequest

    async def authenticate(operation, payload):
        assert operation == "signInWithPassword"
        assert payload["email"] == "vision@example.com"
        return {
            "localId": "user-123",
            "email": "vision@example.com",
            "idToken": "id-token",
            "refreshToken": "refresh-token",
        }

    monkeypatch.setattr(auth_api, "firebase_identity", authenticate)

    result = asyncio.run(auth_api.login(LoginRequest(
        email="vision@example.com",
        password="long-enough-password",
    )))

    assert result["uid"] == "user-123"
    assert result["id_token"] == "id-token"
    assert result["refresh_token"] == "refresh-token"


def test_auth_config_returns_firebase_web_settings(monkeypatch):
    from types import SimpleNamespace
    from app.api import auth as auth_api

    monkeypatch.setattr(
        auth_api,
        "get_settings",
        lambda: SimpleNamespace(
            firebase_api_key="test-web-key",
            firebase_project_id="test-project",
            firebase_auth_domain="",
        ),
    )
    response = client.get("/api/auth/config")
    assert response.status_code == 200
    body = response.json()
    assert body["google_enabled"] is True
    assert body["firebase_auth_domain"] == "test-project.firebaseapp.com"


def test_google_login_requires_token():
    response = client.post("/api/auth/google", json={})
    assert response.status_code == 400


def test_google_login_verifies_firebase_id_token(monkeypatch):
    from app.api import auth as auth_api
    from app.models.schemas import GoogleAuthRequest

    class FakeAuth:
        def verify_id_token(self, token):
            assert token == "firebase-google-id-token"
            return {"uid": "google-uid-1", "email": "user@gmail.com", "name": "Google User"}

    monkeypatch.setattr(auth_api, "get_firebase_auth", lambda: FakeAuth())
    monkeypatch.setattr(auth_api, "get_firestore", lambda: None)

    result = asyncio.run(auth_api.google_login(GoogleAuthRequest(
        id_token="firebase-google-id-token",
        refresh_token="google-refresh",
    )))
    assert result["success"] is True
    assert result["uid"] == "google-uid-1"
    assert result["email"] == "user@gmail.com"
    assert result["display_name"] == "Google User"
    assert result["id_token"] == "firebase-google-id-token"


def test_google_login_exchanges_google_id_token(monkeypatch):
    from app.api import auth as auth_api
    from app.models.schemas import GoogleAuthRequest

    async def fake_identity(operation, payload):
        assert operation == "signInWithIdp"
        assert "providerId=google.com" in payload["postBody"]
        return {
            "localId": "google-uid-2",
            "email": "native@gmail.com",
            "displayName": "Native Google User",
            "idToken": "exchanged-id-token",
            "refreshToken": "exchanged-refresh-token",
        }

    monkeypatch.setattr(auth_api, "firebase_identity", fake_identity)
    monkeypatch.setattr(auth_api, "get_firestore", lambda: None)

    result = asyncio.run(auth_api.google_login(GoogleAuthRequest(google_id_token="raw-google-jwt")))
    assert result["uid"] == "google-uid-2"
    assert result["id_token"] == "exchanged-id-token"
    assert result["refresh_token"] == "exchanged-refresh-token"
