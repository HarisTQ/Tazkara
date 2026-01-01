"""
Session models for JWT refresh tokens.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class Session(BaseModel):
    """User session model for JWT refresh tokens."""

    id: str
    user_id: str
    refresh_token: str
    expires_at: datetime
    created_at: Optional[datetime] = None
    revoked: bool = False

    class Config:
        from_attributes = True


class SSEConnection(BaseModel):
    """SSE connection model for real-time streaming."""

    id: str
    user_id: str
    recording_id: Optional[str] = None
    connected_at: Optional[datetime] = None
    disconnected_at: Optional[datetime] = None
    status: str = "connected"  # connected, disconnected

    class Config:
        from_attributes = True
