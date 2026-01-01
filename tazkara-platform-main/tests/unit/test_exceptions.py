"""
Tests for app/exceptions/ - Custom Exceptions.
"""

# import pytest


class TestBaseExceptions:
    """Tests for base exception classes."""

    def test_app_exception(self) -> None:
        """Test AppException."""
        from app.exceptions.base import AppException

        exc = AppException("Something went wrong", code="ERR_001", details={"key": "value"})
        assert exc.message == "Something went wrong"
        assert exc.code == "ERR_001"
        assert exc.details == {"key": "value"}
        assert str(exc) == "Something went wrong"

    def test_app_exception_defaults(self) -> None:
        """Test AppException with default values."""
        from app.exceptions.base import AppException

        exc = AppException("Error")
        assert exc.code == "APP_ERROR"
        assert exc.details == {}

    def test_validation_error(self) -> None:
        """Test ValidationError."""
        from app.exceptions.base import ValidationError

        exc = ValidationError("Invalid input", details={"field": "email"})
        assert exc.code == "VALIDATION_ERROR"
        assert exc.details["field"] == "email"

    def test_not_found_error(self) -> None:
        """Test NotFoundError."""
        from app.exceptions.base import NotFoundError

        exc = NotFoundError("Recording", "rec-123")
        assert exc.code == "NOT_FOUND"
        assert "rec-123" in exc.message
        assert exc.details["resource"] == "Recording"
        assert exc.details["identifier"] == "rec-123"

    def test_conflict_error(self) -> None:
        """Test ConflictError."""
        from app.exceptions.base import ConflictError

        exc = ConflictError("Resource already exists")
        assert exc.code == "CONFLICT"


class TestAuthExceptions:
    """Tests for authentication exceptions."""

    def test_authentication_error(self) -> None:
        """Test AuthenticationError."""
        from app.exceptions.auth import AuthenticationError

        exc = AuthenticationError()
        assert exc.code == "AUTH_FAILED"
        assert exc.message == "Authentication failed"

    def test_authentication_error_custom_message(self) -> None:
        """Test AuthenticationError with custom message."""
        from app.exceptions.auth import AuthenticationError

        exc = AuthenticationError("Invalid credentials")
        assert exc.message == "Invalid credentials"

    def test_invalid_token_error(self) -> None:
        """Test InvalidTokenError."""
        from app.exceptions.auth import InvalidTokenError

        exc = InvalidTokenError()
        assert exc.code == "INVALID_TOKEN"
        assert "expired" in exc.message.lower() or "invalid" in exc.message.lower()

    def test_insufficient_permissions_error(self) -> None:
        """Test InsufficientPermissionsError."""
        from app.exceptions.auth import InsufficientPermissionsError

        exc = InsufficientPermissionsError()
        assert exc.code == "FORBIDDEN"

    def test_insufficient_permissions_error_with_resource(self) -> None:
        """Test InsufficientPermissionsError with resource."""
        from app.exceptions.auth import InsufficientPermissionsError

        exc = InsufficientPermissionsError(resource="recording")
        assert "recording" in exc.message

    def test_token_expired_error(self) -> None:
        """Test TokenExpiredError."""
        from app.exceptions.auth import TokenExpiredError

        exc = TokenExpiredError()
        assert exc.code == "TOKEN_EXPIRED"


class TestRecordingExceptions:
    """Tests for recording exceptions."""

    def test_recording_not_found_error(self) -> None:
        """Test RecordingNotFoundError."""
        from app.exceptions.recording import RecordingNotFoundError

        exc = RecordingNotFoundError("rec-123")
        assert exc.code == "RECORDING_NOT_FOUND"
        assert "rec-123" in exc.message
        assert exc.details["recording_id"] == "rec-123"

    def test_recording_processing_error(self) -> None:
        """Test RecordingProcessingError."""
        from app.exceptions.recording import RecordingProcessingError

        exc = RecordingProcessingError("Failed to process")
        assert exc.code == "RECORDING_PROCESSING_ERROR"

    def test_recording_processing_error_with_id(self) -> None:
        """Test RecordingProcessingError with recording ID."""
        from app.exceptions.recording import RecordingProcessingError

        exc = RecordingProcessingError("Failed to process", recording_id="rec-123")
        assert exc.details["recording_id"] == "rec-123"

    def test_chunk_upload_error(self) -> None:
        """Test ChunkUploadError."""
        from app.exceptions.recording import ChunkUploadError

        exc = ChunkUploadError("Upload failed")
        assert exc.code == "CHUNK_UPLOAD_ERROR"

    def test_chunk_upload_error_with_index(self) -> None:
        """Test ChunkUploadError with chunk index."""
        from app.exceptions.recording import ChunkUploadError

        exc = ChunkUploadError("Upload failed", chunk_index=5)
        assert exc.details["chunk_index"] == 5

    def test_transcription_error(self) -> None:
        """Test TranscriptionError."""
        from app.exceptions.recording import TranscriptionError

        exc = TranscriptionError("Transcription failed")
        assert exc.code == "TRANSCRIPTION_ERROR"

    def test_transcription_error_with_provider(self) -> None:
        """Test TranscriptionError with provider."""
        from app.exceptions.recording import TranscriptionError

        exc = TranscriptionError("Transcription failed", provider="google")
        assert exc.details["provider"] == "google"


class TestStorageExceptions:
    """Tests for storage exceptions."""

    def test_storage_error(self) -> None:
        """Test StorageError."""
        from app.exceptions.storage import StorageError

        exc = StorageError("Storage operation failed")
        assert exc.code == "STORAGE_ERROR"

    def test_storage_error_with_operation(self) -> None:
        """Test StorageError with operation."""
        from app.exceptions.storage import StorageError

        exc = StorageError("Upload failed", operation="upload")
        assert exc.details["operation"] == "upload"

    def test_file_not_found_error(self) -> None:
        """Test FileNotFoundError."""
        from app.exceptions.storage import FileNotFoundError

        exc = FileNotFoundError("/path/to/file")
        assert exc.code == "FILE_NOT_FOUND"
        assert "/path/to/file" in exc.message
        assert exc.details["path"] == "/path/to/file"

    def test_upload_error(self) -> None:
        """Test UploadError."""
        from app.exceptions.storage import UploadError

        exc = UploadError("Upload failed")
        assert exc.code == "UPLOAD_ERROR"

    def test_upload_error_with_filename(self) -> None:
        """Test UploadError with filename."""
        from app.exceptions.storage import UploadError

        exc = UploadError("Upload failed", filename="test.wav")
        assert exc.details["filename"] == "test.wav"

    def test_bucket_error(self) -> None:
        """Test BucketError."""
        from app.exceptions.storage import BucketError

        exc = BucketError("Bucket not found")
        assert exc.code == "BUCKET_ERROR"

    def test_bucket_error_with_bucket(self) -> None:
        """Test BucketError with bucket name."""
        from app.exceptions.storage import BucketError

        exc = BucketError("Bucket not found", bucket="recordings")
        assert exc.details["bucket"] == "recordings"


class TestExceptionsImport:
    """Tests for exception module imports."""

    def test_all_exceptions_importable(self) -> None:
        """Test that all exceptions can be imported from the module."""
        from app.exceptions import AppException, AuthenticationError, StorageError, ValidationError

        # Just verify they're all importable
        assert AppException is not None
        assert ValidationError is not None
        assert AuthenticationError is not None
        assert StorageError is not None
