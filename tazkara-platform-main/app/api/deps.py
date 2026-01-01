"""
Shared API dependencies for authentication, database sessions, etc.
"""

from typing import Optional

from fastapi import Header, HTTPException, status

from app.services.auth_service import auth_service


async def get_current_user_id(
    authorization: Optional[str] = Header(None, alias="Authorization")
) -> Optional[str]:
    """
    Extract and validate user ID from authorization header.
    Returns None if no valid token provided (for optional auth).
    """
    if not authorization:
        return None

    return auth_service.get_user_id_from_token(authorization)


async def require_auth(authorization: str = Header(..., alias="Authorization")) -> str:
    """
    Require authentication - raises 401 if not authenticated.
    """
    user_id = auth_service.get_user_id_from_token(authorization)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )
    return user_id
