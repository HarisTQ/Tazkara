"""
Pydantic models for request/response validation.
"""

from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel

# ============================================================
# TRANSCRIPTION SCHEMAS
# ============================================================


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


# ============================================================
# CHAT SCHEMAS
# ============================================================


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


# ============================================================
# HEALTH/STATUS SCHEMAS
# ============================================================


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    version: str
    python_version: str
    timestamp: str
    dependencies: Dict[str, str]


class VersionResponse(BaseModel):
    """Version response."""

    version: str
    status: str


# ============================================================
# RECORDING SCHEMAS
# ============================================================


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


# ============================================================
# HISTORY SCHEMAS
# ============================================================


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


# ============================================================
# AUTH SCHEMAS
# ============================================================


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
