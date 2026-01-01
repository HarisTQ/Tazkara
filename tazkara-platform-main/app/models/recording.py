"""
Recording models for database representation.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class RecordingCreate(BaseModel):
    """Create recording request."""

    filename: Optional[str] = None
    content_type: Optional[str] = None


class RecordingResponse(BaseModel):
    """Recording response."""

    id: str
    filename: str
    storage_path: str
    public_url: Optional[str] = None
    content_type: Optional[str] = None
    size: Optional[int] = None
    user_id: Optional[str] = None
    created_at: Optional[datetime] = None


class Recording(BaseModel):
    """Recording database model."""

    id: str
    filename: str
    storage_path: str
    file_url: Optional[str] = None
    file_size: Optional[int] = None
    content_type: Optional[str] = None
    detected_language: Optional[str] = None
    user_id: Optional[str] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class RecordingChunk(BaseModel):
    """Recording chunk for streaming uploads."""

    id: str
    recording_id: str
    chunk_number: int
    size: int
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True
