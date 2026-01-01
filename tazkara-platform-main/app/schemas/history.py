"""
History-related schemas.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class HistoryCreate(BaseModel):
    """Create history entry request."""

    title: Optional[str] = None
    description: Optional[str] = None


class HistoryResponse(BaseModel):
    """History entry response."""

    id: str
    user_id: str
    recording_id: Optional[str] = None
    transcription_id: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class HistoryUpdate(BaseModel):
    """Update history entry request."""

    title: Optional[str] = None
    description: Optional[str] = None
