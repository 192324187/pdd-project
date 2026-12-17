import pytest
from fastapi import HTTPException

from app.api.face_recognition import enroll_face, face_recognition


@pytest.mark.asyncio
async def test_face_recognition_rejects_missing_consent():
    with pytest.raises(HTTPException) as exc:
        await face_recognition(file=None, consent_confirmed=False, user={"uid": "user-1"})

    assert exc.value.status_code == 403


@pytest.mark.asyncio
async def test_face_enrollment_requires_recognition_and_subject_consent():
    with pytest.raises(HTTPException) as exc:
        await enroll_face(
            display_name="Test contact",
            consent_confirmed=True,
            recognition_consent=False,
            file=None,
            user={"uid": "user-1"},
        )

    assert exc.value.status_code == 403
