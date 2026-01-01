"""
Database models for the application.
"""

# Chat models
from app.models.chat import ChatMessage, ChatRequest, ChatSession

# History models
from app.models.history import History, HistoryCreate, HistoryResponse

# Recording models
from app.models.recording import Recording, RecordingChunk, RecordingCreate, RecordingResponse

# Legacy imports from schemas.py for backward compatibility
from app.models.schemas import HealthResponse, VersionResponse

# Session models
from app.models.session import Session, SSEConnection

# Transcript models
from app.models.transcript import (
    Transcript,
    TranscriptionJob,
    TranscriptionOrchestratorRequest,
    TranscriptionResponse,
)

# User models
from app.models.user import AuthResponse, User, UserInfo, UserUpdate

__all__ = [
    # User
    "User",
    "UserInfo",
    "UserUpdate",
    "AuthResponse",
    # Recording
    "Recording",
    "RecordingCreate",
    "RecordingResponse",
    "RecordingChunk",
    # Transcript
    "Transcript",
    "TranscriptionJob",
    "TranscriptionOrchestratorRequest",
    "TranscriptionResponse",
    # History
    "History",
    "HistoryCreate",
    "HistoryResponse",
    # Chat
    "ChatRequest",
    "ChatMessage",
    "ChatSession",
    # Session
    "Session",
    "SSEConnection",
    # Health (legacy)
    "HealthResponse",
    "VersionResponse",
]
