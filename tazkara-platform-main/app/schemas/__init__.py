"""
Pydantic schemas for request/response validation.
"""

from app.schemas.chat import ChatMessage, ChatRequest, ChatResponse
from app.schemas.chunk import ChunkResponse, ChunkStatus, ChunkUpload
from app.schemas.common import ErrorResponse, PaginatedResponse, PaginationParams, SuccessResponse
from app.schemas.health import HealthResponse, VersionResponse
from app.schemas.history import HistoryCreate, HistoryResponse, HistoryUpdate
from app.schemas.recording import RecordingCreate, RecordingResponse, RecordingStatus
from app.schemas.token import AuthResponse, RefreshTokenRequest, TokenResponse
from app.schemas.transcript import (
    TranscriptionOrchestratorRequest,
    TranscriptionResponse,
    TranscriptResponse,
)
from app.schemas.user import UserCreate, UserInfo, UserResponse, UserUpdate

__all__ = [
    # Common
    "PaginationParams",
    "PaginatedResponse",
    "ErrorResponse",
    "SuccessResponse",
    # User
    "UserInfo",
    "UserCreate",
    "UserUpdate",
    "UserResponse",
    # Token/Auth
    "TokenResponse",
    "AuthResponse",
    "RefreshTokenRequest",
    # Recording
    "RecordingCreate",
    "RecordingResponse",
    "RecordingStatus",
    # Chunk
    "ChunkUpload",
    "ChunkResponse",
    "ChunkStatus",
    # Transcript
    "TranscriptionOrchestratorRequest",
    "TranscriptionResponse",
    "TranscriptResponse",
    # Chat
    "ChatRequest",
    "ChatMessage",
    "ChatResponse",
    # History
    "HistoryCreate",
    "HistoryResponse",
    "HistoryUpdate",
    # Health
    "HealthResponse",
    "VersionResponse",
]
