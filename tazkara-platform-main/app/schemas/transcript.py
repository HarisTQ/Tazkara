"""
Transcription-related schemas.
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


class TranscriptResponse(BaseModel):
    """Transcript response."""

    id: str
    recording_id: str
    transcript: str
    language: str
    confidence: float
    created_at: Optional[datetime] = None
