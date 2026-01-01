"""
Chat models for database representation.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class ChatRequest(BaseModel):
    """Request body for chat endpoints."""

    message: Optional[str] = None
    custom_format: Optional[str] = None


class ChatMessage(BaseModel):
    """Chat message model."""

    id: Optional[str] = None
    history_id: str
    role: str  # "user" or "assistant"
    content: str
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ChatSession(BaseModel):
    """Chat session model."""

    id: str
    user_id: str
    history_id: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
