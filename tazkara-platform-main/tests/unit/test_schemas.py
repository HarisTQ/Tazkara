"""
Tests for app/schemas/ - Pydantic Schemas.
"""

from datetime import datetime

# import pytest


class TestCommonSchemas:
    """Tests for common schemas."""

    def test_pagination_params_defaults(self) -> None:
        """Test PaginationParams default values."""
        from app.schemas.common import PaginationParams

        params = PaginationParams()
        assert params.page == 1
        assert params.per_page == 20

    def test_pagination_params_custom(self) -> None:
        """Test PaginationParams with custom values."""
        from app.schemas.common import PaginationParams

        params = PaginationParams(page=5, per_page=50)
        assert params.page == 5
        assert params.per_page == 50

    def test_error_response(self) -> None:
        """Test ErrorResponse schema."""
        from app.schemas.common import ErrorResponse

        error = ErrorResponse(detail="Something went wrong", code="ERR_001")
        assert error.detail == "Something went wrong"
        assert error.code == "ERR_001"

    def test_success_response(self) -> None:
        """Test SuccessResponse schema."""
        from app.schemas.common import SuccessResponse

        success = SuccessResponse(success=True, message="Operation completed")
        assert success.success is True
        assert success.message == "Operation completed"


class TestUserSchemas:
    """Tests for user schemas."""

    def test_user_info(self) -> None:
        """Test UserInfo schema."""
        from app.schemas.user import UserInfo

        user = UserInfo(
            id="user-123",
            email="test@example.com",
            name="Test User",
            avatar_url="https://example.com/avatar.png",
        )
        assert user.id == "user-123"
        assert user.email == "test@example.com"

    def test_user_info_minimal(self) -> None:
        """Test UserInfo with minimal fields."""
        from app.schemas.user import UserInfo

        user = UserInfo(id="user-123")
        assert user.id == "user-123"
        assert user.email is None

    def test_user_create(self) -> None:
        """Test UserCreate schema."""
        from app.schemas.user import UserCreate

        user = UserCreate(email="test@example.com", password="secret123")
        assert user.email == "test@example.com"
        assert user.password == "secret123"

    def test_user_update(self) -> None:
        """Test UserUpdate schema."""
        from app.schemas.user import UserUpdate

        update = UserUpdate(name="New Name")
        assert update.name == "New Name"
        assert update.avatar_url is None


class TestTokenSchemas:
    """Tests for token schemas."""

    def test_token_response(self) -> None:
        """Test TokenResponse schema."""
        from app.schemas.token import TokenResponse

        token = TokenResponse(
            access_token="access-123",
            refresh_token="refresh-456",
        )
        assert token.access_token == "access-123"
        assert token.token_type == "bearer"

    def test_auth_response(self) -> None:
        """Test AuthResponse schema."""
        from app.schemas.token import AuthResponse
        from app.schemas.user import UserInfo

        user = UserInfo(id="user-123", email="test@example.com")
        auth = AuthResponse(
            access_token="access-123",
            refresh_token="refresh-456",
            user=user,
        )
        assert auth.user.id == "user-123"

    def test_refresh_token_request(self) -> None:
        """Test RefreshTokenRequest schema."""
        from app.schemas.token import RefreshTokenRequest

        request = RefreshTokenRequest(refresh_token="refresh-456")
        assert request.refresh_token == "refresh-456"


class TestRecordingSchemas:
    """Tests for recording schemas."""

    def test_recording_create(self) -> None:
        """Test RecordingCreate schema."""
        from app.schemas.recording import RecordingCreate

        recording = RecordingCreate(filename="test.wav", content_type="audio/wav")
        assert recording.filename == "test.wav"

    def test_recording_response(self) -> None:
        """Test RecordingResponse schema."""
        from app.schemas.recording import RecordingResponse

        recording = RecordingResponse(
            id="rec-123",
            filename="test.wav",
            storage_path="/recordings/test.wav",
            public_url="https://example.com/test.wav",
        )
        assert recording.id == "rec-123"

    def test_recording_status(self) -> None:
        """Test RecordingStatus schema."""
        from app.schemas.recording import RecordingStatus

        status = RecordingStatus(id="rec-123", status="processing", progress=0.5)
        assert status.status == "processing"
        assert status.progress == 0.5


class TestChunkSchemas:
    """Tests for chunk schemas."""

    def test_chunk_upload(self) -> None:
        """Test ChunkUpload schema."""
        from app.schemas.chunk import ChunkUpload

        chunk = ChunkUpload(chunk_number=1, duration_ms=5000)
        assert chunk.chunk_number == 1
        assert chunk.duration_ms == 5000

    def test_chunk_response(self) -> None:
        """Test ChunkResponse schema."""
        from app.schemas.chunk import ChunkResponse

        now = datetime.now()
        chunk = ChunkResponse(
            chunk_id="chunk-123",
            recording_id="rec-123",
            chunk_number=1,
            status="uploaded",
            file_url="https://example.com/chunk.m4a",
            file_size=1024,
            created_at=now,
        )
        assert chunk.file_size == 1024
        assert chunk.chunk_number == 1
        assert chunk.status == "uploaded"

    def test_chunk_status(self) -> None:
        """Test ChunkStatus schema."""
        from app.schemas.chunk import ChunkStatus

        status = ChunkStatus(
            chunk_id="chunk-123",
            chunk_number=1,
            status="uploaded",
            uploaded=True,
            size=1024,
        )
        assert status.uploaded is True
        assert status.chunk_number == 1


class TestTranscriptSchemas:
    """Tests for transcript schemas."""

    def test_transcription_orchestrator_request(self) -> None:
        """Test TranscriptionOrchestratorRequest schema."""
        from app.schemas.transcript import TranscriptionOrchestratorRequest

        request = TranscriptionOrchestratorRequest(
            provider="google",
            credentials={"api_key": "test-key"},
            language_code="en-US",
        )
        assert request.provider == "google"
        assert request.auto_detect is False

    def test_transcription_response(self) -> None:
        """Test TranscriptionResponse schema."""
        from app.schemas.transcript import TranscriptionResponse

        response = TranscriptionResponse(
            transcript="Hello world",
            detected_language="en-US",
            language_name="English (US)",
            confidence=0.95,
            provider="google",
        )
        assert response.transcript == "Hello world"
        assert response.confidence == 0.95

    def test_transcript_response(self) -> None:
        """Test TranscriptResponse schema."""
        from app.schemas.transcript import TranscriptResponse

        transcript = TranscriptResponse(
            id="trans-123",
            recording_id="rec-123",
            transcript="Hello world",
            language="en-US",
            confidence=0.95,
        )
        assert transcript.id == "trans-123"


class TestChatSchemas:
    """Tests for chat schemas."""

    def test_chat_request(self) -> None:
        """Test ChatRequest schema."""
        from app.schemas.chat import ChatRequest

        request = ChatRequest(message="Hello", custom_format="summary")
        assert request.message == "Hello"

    def test_chat_message(self) -> None:
        """Test ChatMessage schema."""
        from app.schemas.chat import ChatMessage

        message = ChatMessage(
            history_id="hist-123",
            role="user",
            content="Hello",
        )
        assert message.role == "user"

    def test_chat_response(self) -> None:
        """Test ChatResponse schema."""
        from app.schemas.chat import ChatResponse

        response = ChatResponse(message="Hi there!", history_id="hist-123")
        assert response.message == "Hi there!"


class TestHistorySchemas:
    """Tests for history schemas."""

    def test_history_create(self) -> None:
        """Test HistoryCreate schema."""
        from app.schemas.history import HistoryCreate

        history = HistoryCreate(title="Meeting Notes", description="Team meeting")
        assert history.title == "Meeting Notes"

    def test_history_response(self) -> None:
        """Test HistoryResponse schema."""
        from app.schemas.history import HistoryResponse

        history = HistoryResponse(
            id="hist-123",
            user_id="user-123",
            recording_id="rec-123",
            title="Meeting Notes",
        )
        assert history.id == "hist-123"

    def test_history_update(self) -> None:
        """Test HistoryUpdate schema."""
        from app.schemas.history import HistoryUpdate

        update = HistoryUpdate(title="Updated Title")
        assert update.title == "Updated Title"


class TestHealthSchemas:
    """Tests for health schemas."""

    def test_health_response(self) -> None:
        """Test HealthResponse schema."""
        from app.schemas.health import HealthResponse

        health = HealthResponse(
            status="healthy",
            version="1.0.0",
            python_version="3.13",
            timestamp="2024-01-01T00:00:00Z",
            dependencies={"supabase": "ok", "openai": "ok"},
        )
        assert health.status == "healthy"

    def test_version_response(self) -> None:
        """Test VersionResponse schema."""
        from app.schemas.health import VersionResponse

        version = VersionResponse(version="1.0.0", status="running")
        assert version.version == "1.0.0"
