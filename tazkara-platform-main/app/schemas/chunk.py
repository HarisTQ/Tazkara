"""
Audio chunk-related schemas for API requests/responses.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class ChunkUpload(BaseModel):
    """Chunk upload metadata (sent as form data)."""

    chunk_number: int
    duration_ms: Optional[int] = None  # Duration of this chunk in milliseconds


class ChunkResponse(BaseModel):
    """Chunk upload response."""

    chunk_id: str
    recording_id: str
    chunk_number: int
    status: str  # uploaded, queued, transcribing, transcribed, failed
    file_url: str
    file_size: int
    duration_ms: Optional[int] = None
    transcription_job_id: Optional[str] = None
    created_at: datetime


class ChunkStatus(BaseModel):
    """Chunk status."""

    chunk_id: str
    chunk_number: int
    status: str
    uploaded: bool
    size: Optional[int] = None
    duration_ms: Optional[int] = None
    transcript: Optional[str] = None
    error_message: Optional[str] = None


class ChunkTranscriptResponse(BaseModel):
    """Chunk transcript response."""

    chunk_id: str
    chunk_number: int
    transcript: str
    status: str
