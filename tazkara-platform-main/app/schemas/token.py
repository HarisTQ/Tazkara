"""
Authentication token schemas.
"""

from typing import Optional

from pydantic import BaseModel

from app.schemas.user import UserInfo


class TokenResponse(BaseModel):
    """Token response."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_at: Optional[int] = None


class AuthResponse(BaseModel):
    """Authentication response."""

    access_token: str
    refresh_token: str
    user: UserInfo
    expires_at: Optional[int] = None


class RefreshTokenRequest(BaseModel):
    """Refresh token request."""

    refresh_token: str
