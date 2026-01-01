"""
Application exceptions.
"""

from app.exceptions.auth import (
    AuthenticationError,
    InsufficientPermissionsError,
    InvalidTokenError,
    TokenExpiredError,
)
from app.exceptions.base import AppException, ConflictError, NotFoundError, ValidationError
from app.exceptions.recording import (
    ChunkUploadError,
    RecordingNotFoundError,
    RecordingProcessingError,
    TranscriptionError,
)
from app.exceptions.storage import BucketError, FileNotFoundError, StorageError, UploadError

__all__ = [
    # Base
    "AppException",
    "ValidationError",
    "NotFoundError",
    "ConflictError",
    # Auth
    "AuthenticationError",
    "InvalidTokenError",
    "InsufficientPermissionsError",
    "TokenExpiredError",
    # Recording
    "RecordingNotFoundError",
    "RecordingProcessingError",
    "ChunkUploadError",
    "TranscriptionError",
    # Storage
    "StorageError",
    "FileNotFoundError",
    "UploadError",
    "BucketError",
]
