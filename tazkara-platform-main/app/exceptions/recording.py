"""
Recording-related exceptions.
"""

from typing import Optional

from app.exceptions.base import AppException


class RecordingNotFoundError(AppException):
    """Recording not found exception."""

    def __init__(self, recording_id: str):
        super().__init__(
            message=f"Recording '{recording_id}' not found",
            code="RECORDING_NOT_FOUND",
            details={"recording_id": recording_id},
        )


class RecordingProcessingError(AppException):
    """Recording processing error exception."""

    def __init__(self, message: str, recording_id: Optional[str] = None):
        details = {}
        if recording_id:
            details["recording_id"] = recording_id
        super().__init__(message, code="RECORDING_PROCESSING_ERROR", details=details)


class ChunkUploadError(AppException):
    """Chunk upload error exception."""

    def __init__(self, message: str, chunk_index: Optional[int] = None):
        details = {}
        if chunk_index is not None:
            details["chunk_index"] = chunk_index
        super().__init__(message, code="CHUNK_UPLOAD_ERROR", details=details)


class TranscriptionError(AppException):
    """Transcription error exception."""

    def __init__(self, message: str, provider: Optional[str] = None):
        details = {}
        if provider:
            details["provider"] = provider
        super().__init__(message, code="TRANSCRIPTION_ERROR", details=details)
