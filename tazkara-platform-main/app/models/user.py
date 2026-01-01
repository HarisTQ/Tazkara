"""
User models for database representation.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class UserInfo(BaseModel):
    """User information."""

    id: str
    email: Optional[str] = None
    name: Optional[str] = None
    avatar_url: Optional[str] = None


class UserUpdate(BaseModel):
    """Payload for updating user information."""

    name: Optional[str] = None
    avatar_url: Optional[str] = None


class AuthResponse(BaseModel):
    """Authentication response."""

    access_token: str
    refresh_token: str
    user: UserInfo
    expires_at: Optional[int] = None


class User(BaseModel):
    """User database model."""

    id: str
    user_id: str
    email: Optional[str] = None
    name: Optional[str] = None
    avatar_url: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
