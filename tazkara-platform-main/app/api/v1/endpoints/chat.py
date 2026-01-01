"""
Chat endpoints for AI-powered conversations.
"""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Body, Header, HTTPException

from app.models.schemas import ChatRequest
from app.services.auth_service import auth_service
from app.services.chat_service import chat_service

router = APIRouter(prefix="/api/chat", tags=["Chat"])


@router.post("/{history_id}")
async def chat_with_history(
    history_id: str,
    request: ChatRequest = Body(...),
    authorization: Optional[str] = Header(None),
) -> Dict[str, Any]:
    """
    Send a chat message for a specific history entry.

    The AI will use the transcript associated with the history entry
    to provide context-aware responses, understand intent, and reply
    in the user's language.
    """
    try:
        if not request.message:
            raise HTTPException(
                status_code=400, detail="A 'message' in the request body is required."
            )

        user_id = auth_service.get_user_id_from_token(authorization)

        result = chat_service.chat(
            history_id=history_id,
            message=request.message,
            user_id=user_id,
        )

        if "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])

        return result

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat failed: {str(e)}")


@router.get("/{history_id}/messages")
async def get_chat_messages(
    history_id: str,
    authorization: Optional[str] = Header(None),
) -> List[Dict[str, Any]]:
    """Get all chat messages for a history entry."""
    try:
        return chat_service.get_chat_messages(history_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get messages: {str(e)}")


@router.delete("/{history_id}/messages")
async def delete_chat_messages(
    history_id: str,
    authorization: Optional[str] = Header(None),
) -> Dict[str, Any]:
    """Delete all chat messages for a history entry."""
    try:
        success = chat_service.delete_chat_messages(history_id)
        return {"success": success, "history_id": history_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete messages: {str(e)}")


@router.get("/test", include_in_schema=False)
async def test_chat() -> Dict[str, Any]:
    """Test endpoint to verify chat service is working."""
    return {
        "status": "ok",
        "message": "Chat service is operational",
    }
