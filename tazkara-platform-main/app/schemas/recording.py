"""
Recording-related schemas for API requests/responses.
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


class RecordingStatus(BaseModel):
    """Recording status response."""

    id: str
    status: str  # "pending", "processing", "completed", "failed"
    progress: Optional[float] = None


# Session-based recording schemas
class RecordingSessionCreate(BaseModel):
    """Create recording session request."""

    session_id: Optional[str] = None  # Optional - will be generated if not provided


class RecordingSessionResponse(BaseModel):
    """Recording session response."""

    session_id: str
    recording_id: str
    status: str  # active, completed, processing, transcribed, failed
    created_at: datetime


class RecordingSessionStatus(BaseModel):
    """Recording session status response."""

    session_id: str
    recording_id: str
    status: str
    chunks_uploaded: int
    chunks_transcribed: int
    total_chunks: int
    progress: int  # percentage 0-100
    total_duration_ms: int
    estimated_completion: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None


class RecordingCompleteResponse(BaseModel):
    """Recording complete response."""

    session_id: str
    recording_id: str
    status: str
    total_chunks: int
    total_duration_ms: int
    completed_at: datetime
