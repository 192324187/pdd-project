import logging

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.firebase import get_firestore
from app.core.security import get_current_user

router = APIRouter(prefix="/api/history", tags=["History"])
logger = logging.getLogger(__name__)


@router.get("")
async def get_history(limit: int = 50, user: dict = Depends(get_current_user)):
    if limit < 1 or limit > 200:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "limit must be between 1 and 200")
    db = get_firestore()
    if db is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Firestore is unavailable")
    try:
        query = (
            db.collection("users")
            .document(user["uid"])
            .collection("detection_history")
            .order_by("created_at", direction="DESCENDING")
            .limit(limit)
            .stream()
        )
        history = []
        for doc in query:
            record = doc.to_dict()
            record["history_id"] = doc.id
            history.append(record)
        return {"success": True, "history": history}
    except Exception as exc:
        logger.exception("History retrieval failed")
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "History storage is unavailable") from exc


@router.delete("/{history_id}")
async def delete_history(history_id: str, user: dict = Depends(get_current_user)):
    db = get_firestore()
    if db is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Firestore is unavailable")
    try:
        ref = (
            db.collection("users")
            .document(user["uid"])
            .collection("detection_history")
            .document(history_id)
        )
        doc = ref.get()
        if not doc.exists:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "History item not found")
        ref.delete()
        return {"success": True, "message": "History deleted"}
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("History deletion failed")
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "History storage is unavailable") from exc
