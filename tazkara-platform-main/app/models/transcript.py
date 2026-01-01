"""
Transcript models for database representation.
"""

from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel


class TranscriptionOrchestratorRequest(BaseModel):
    """Request body for transcription orchestrator endpoint."""

    provider: str
    credentials: Dict[str, Any]  # Provider-specific credentials (REQUIRED)
    language_code: Optional[str] = None
    auto_detect: bool = False
    auto_fallback: bool = True
    region: Optional[str] = None


class TranscriptionResponse(BaseModel):
    """Response from transcription endpoint."""

    transcript: str
    detected_language: str
    language_name: str
    confidence: float
    provider: str
    metadata: Optional[Dict[str, Any]] = None


class Transcript(BaseModel):
    """Transcript database model."""

    id: str
    recording_id: str
    user_id: Optional[str] = None
    transcript: str
    language: Optional[str] = None
    provider: Optional[str] = None
    confidence: Optional[float] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TranscriptionJob(BaseModel):
    """Transcription job for background processing."""

    id: str
    recording_id: str
    status: str  # pending, processing, completed, failed
    provider: Optional[str] = None
    error_message: Optional[str] = None
    created_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True
