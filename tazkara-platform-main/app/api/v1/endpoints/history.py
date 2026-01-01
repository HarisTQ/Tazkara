"""
History endpoints for managing history entries.
"""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Header, HTTPException, Query

from app.services.auth_service import auth_service
from app.services.history_service import history_service

router = APIRouter(prefix="/api/history", tags=["History"])


@router.get("")
async def list_history(
    authorization: str = Header(...),
    limit: int = Query(default=50, ge=1, le=100),
) -> List[Dict[str, Any]]:
    """Get all history entries for the authenticated user."""
    try:
        user_id = auth_service.get_user_id_from_token(authorization)
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid or expired token")
        return history_service.get_all(user_id=user_id, limit=limit)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get history: {str(e)}")


@router.get("/{history_id}")
async def get_history(
    history_id: str,
    authorization: str = Header(...),
) -> Dict[str, Any]:
    """Get a specific history entry by ID."""
    try:
        user_id = auth_service.get_user_id_from_token(authorization)
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid or expired token")

        result = history_service.get_by_id(history_id=history_id, user_id=user_id)
        if not result:
            raise HTTPException(status_code=404, detail="History entry not found")
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get history: {str(e)}")


@router.post("")
async def create_history(
    authorization: str = Header(...),
    recording_id: str = Query(...),
    title: Optional[str] = Query(None),
) -> Dict[str, Any]:
    """Create a new history entry."""
    try:
        user_id = auth_service.get_user_id_from_token(authorization)
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid or expired token")

        result = history_service.create(
            user_id=user_id,
            recording_id=recording_id,
            title=title,
        )

        if not result:
            raise HTTPException(status_code=500, detail="Failed to create history entry")

        return result

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create history: {str(e)}")


@router.delete("/{history_id}")
async def delete_history(
    history_id: str,
    authorization: str = Header(...),
) -> Dict[str, Any]:
    """Delete a history entry."""
    try:
        user_id = auth_service.get_user_id_from_token(authorization)
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid or expired token")

        success = history_service.delete(history_id=history_id, user_id=user_id)
        if not success:
            # This could be 404 if the entry doesn't exist or 403 if it's not theirs
            # For simplicity, we can return a generic failure message.
            raise HTTPException(
                status_code=404,
                detail="Failed to delete history entry. It may not exist or no permission.",
            )

        return {"success": success, "deleted_id": history_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete history: {str(e)}")
