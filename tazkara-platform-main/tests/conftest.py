"""
Pytest configuration and shared fixtures for comprehensive testing.
"""

from typing import Any, Dict, Generator
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

# Sample test data
TEST_USER_ID = "test-user-id-123"
TEST_USER_EMAIL = "test@example.com"
TEST_RECORDING_ID = "test-recording-id-456"
TEST_HISTORY_ID = "test-history-id-789"
TEST_TRANSCRIPTION_ID = "test-transcription-id-012"
TEST_ACCESS_TOKEN = "test-access-token"
TEST_REFRESH_TOKEN = "test-refresh-token"


@pytest.fixture
def mock_env_vars(monkeypatch: pytest.MonkeyPatch) -> None:
    """Set up mock environment variables for testing."""
    monkeypatch.setenv("SUPABASE_URL", "https://test.supabase.co")
    monkeypatch.setenv("SUPABASE_SERVICE_KEY", "test-service-key")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "test-anon-key")
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key")
    monkeypatch.setenv("GOOGLE_API_KEY", "test-google-key")


@pytest.fixture
def sample_audio_bytes() -> bytes:
    """Return sample WAV audio file bytes for testing."""
    wav_header = (
        b"RIFF"
        + b"\x24\x00\x00\x00"  # ChunkSize
        + b"WAVE"
        + b"fmt "
        + b"\x10\x00\x00\x00"  # Subchunk1Size
        + b"\x01\x00"  # AudioFormat (PCM)
        + b"\x01\x00"  # NumChannels (mono)
        + b"\x44\xAC\x00\x00"  # SampleRate (44100)
        + b"\x88\x58\x01\x00"  # ByteRate
        + b"\x02\x00"  # BlockAlign
        + b"\x10\x00"  # BitsPerSample (16-bit)
        + b"data"
        + b"\x00\x00\x00\x00"  # Subchunk2Size (no audio data)
    )
    return wav_header


@pytest.fixture
def mock_supabase_response() -> MagicMock:
    """Create a mock Supabase response object."""
    response = MagicMock()
    response.data = []
    return response


@pytest.fixture
def mock_supabase_client() -> MagicMock:
    """Create a mock Supabase client with common method chains."""
    mock_client = MagicMock()

    # Mock auth methods
    mock_user = MagicMock()
    mock_user.id = TEST_USER_ID
    mock_user.email = TEST_USER_EMAIL
    mock_user.user_metadata = {"full_name": "Test User"}
    mock_user.created_at = "2025-01-01T00:00:00Z"
    mock_user.last_sign_in_at = "2025-01-15T10:00:00Z"

    mock_auth_response = MagicMock()
    mock_auth_response.user = mock_user

    mock_client.auth.get_user.return_value = mock_auth_response
    mock_client.auth.sign_in_with_oauth.return_value = MagicMock(
        url="https://accounts.google.com/o/oauth2/v2/auth?test=true"
    )
    mock_client.auth.sign_out.return_value = None
    mock_client.auth.refresh_session.return_value = MagicMock(
        session=MagicMock(
            access_token="new-access-token",
            refresh_token="new-refresh-token",
            expires_at=1234567890,
            token_type="bearer",
        )
    )
    mock_client.auth.set_session.return_value = MagicMock()

    # Mock storage methods
    mock_storage = MagicMock()
    mock_storage.upload.return_value = {"path": "test-path.wav"}
    mock_storage.get_public_url.return_value = "https://test.supabase.co/storage/test.wav"
    mock_storage.download.return_value = b"audio-bytes"
    mock_storage.remove.return_value = None
    mock_client.storage.from_.return_value = mock_storage
    mock_client.storage.list_buckets.return_value = [{"name": "recordings", "id": "recordings"}]
    mock_client.storage.create_bucket.return_value = None

    # Mock table methods with chainable pattern
    def create_table_mock(table_name: str) -> MagicMock:
        table_mock = MagicMock()

        # Default response
        default_response = MagicMock()
        default_response.data = []

        # Create chainable methods
        table_mock.select.return_value = table_mock
        table_mock.insert.return_value = table_mock
        table_mock.update.return_value = table_mock
        table_mock.upsert.return_value = table_mock
        table_mock.delete.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.neq.return_value = table_mock
        table_mock.order.return_value = table_mock
        table_mock.limit.return_value = table_mock
        table_mock.single.return_value = table_mock
        table_mock.execute.return_value = default_response

        return table_mock

    mock_client.table.side_effect = create_table_mock

    return mock_client


@pytest.fixture
def test_client(mock_env_vars: None) -> Generator[TestClient, None, None]:
    """Create a test client for the FastAPI app with mocked dependencies."""
    with patch("app.core.config.get_supabase_client") as mock_get_client:
        mock_client = MagicMock()

        # Setup basic mocks for health check
        mock_client.auth.get_user.return_value = MagicMock(user=None)

        mock_get_client.return_value = mock_client

        # Clear the LRU cache before importing app
        from app.core.config import get_supabase_client

        get_supabase_client.cache_clear()

        from app.main import app

        with TestClient(app) as client:
            yield client


@pytest.fixture
def authenticated_test_client(
    mock_env_vars: None, mock_supabase_client: MagicMock
) -> Generator[TestClient, None, None]:
    """Create a test client with authenticated user setup."""
    with patch("app.core.config.get_supabase_client", return_value=mock_supabase_client):
        with patch(
            "app.services.auth_service.get_supabase_client", return_value=mock_supabase_client
        ):
            # Clear the LRU cache
            from app.core.config import get_supabase_client

            get_supabase_client.cache_clear()

            from app.main import app

            with TestClient(app) as client:
                yield client


@pytest.fixture
def mock_openai_client() -> MagicMock:
    """Create a mock OpenAI client."""
    mock_client = MagicMock()

    # Mock transcription
    mock_transcription = MagicMock()
    mock_transcription.text = "This is a test transcription."
    mock_client.audio.transcriptions.create.return_value = mock_transcription

    # Mock chat completion
    mock_choice = MagicMock()
    mock_choice.message.content = "This is a test response from the AI."
    mock_completion = MagicMock()
    mock_completion.choices = [mock_choice]
    mock_client.chat.completions.create.return_value = mock_completion

    return mock_client


@pytest.fixture
def mock_google_speech_client() -> MagicMock:
    """Create a mock Google Speech client."""
    mock_client = MagicMock()

    # Mock recognition result
    mock_alternative = MagicMock()
    mock_alternative.transcript = "Test transcript from Google."
    mock_alternative.confidence = 0.95
    mock_alternative.language_code = "en-US"

    mock_result = MagicMock()
    mock_result.alternatives = [mock_alternative]

    mock_response = MagicMock()
    mock_response.results = [mock_result]

    mock_client.recognize.return_value = mock_response

    return mock_client


@pytest.fixture
def sample_recording_data() -> Dict[str, Any]:
    """Return sample recording data."""
    return {
        "id": TEST_RECORDING_ID,
        "filename": "test-audio.wav",
        "storage_path": "test-path.wav",
        "public_url": "https://test.supabase.co/storage/test-path.wav",
        "content_type": "audio/wav",
        "size": 1024,
        "user_id": TEST_USER_ID,
        "detected_language": "en-US",
        "created_at": "2025-01-15T10:00:00Z",
    }


@pytest.fixture
def sample_history_data() -> Dict[str, Any]:
    """Return sample history data."""
    return {
        "id": TEST_HISTORY_ID,
        "user_id": TEST_USER_ID,
        "recording_id": TEST_RECORDING_ID,
        "transcription_id": TEST_TRANSCRIPTION_ID,
        "title": "Test Meeting",
        "summary": "A test meeting summary.",
        "full_text": "This is the full transcript of the test meeting.",
        "interaction_date": "2025-01-15",
        "created_at": "2025-01-15T10:00:00Z",
    }


@pytest.fixture
def sample_transcription_data() -> Dict[str, Any]:
    """Return sample transcription data."""
    return {
        "id": TEST_TRANSCRIPTION_ID,
        "recording_id": TEST_RECORDING_ID,
        "user_id": TEST_USER_ID,
        "transcript": "This is a test transcript.",
        "provider": "google",
        "confidence": 0.95,
        "language_code": "en-US",
        "detected_language": "en-US",
        "created_at": "2025-01-15T10:00:00Z",
    }


@pytest.fixture
def sample_user_data() -> Dict[str, Any]:
    """Return sample user data."""
    return {
        "id": TEST_USER_ID,
        "email": TEST_USER_EMAIL,
        "display_name": "Test User",
        "avatar_url": "https://example.com/avatar.png",
        "created_at": "2025-01-01T00:00:00Z",
        "updated_at": "2025-01-15T10:00:00Z",
    }


@pytest.fixture
def sample_chat_messages() -> list:
    """Return sample chat messages."""
    return [
        {
            "id": "msg-1",
            "history_id": TEST_HISTORY_ID,
            "user_id": TEST_USER_ID,
            "role": "user",
            "content": "What was discussed in the meeting?",
            "created_at": "2025-01-15T10:00:00Z",
        },
        {
            "id": "msg-2",
            "history_id": TEST_HISTORY_ID,
            "user_id": TEST_USER_ID,
            "role": "assistant",
            "content": "The meeting covered project updates and deadlines.",
            "created_at": "2025-01-15T10:00:01Z",
        },
    ]


def create_mock_table_response(data: Any) -> MagicMock:
    """Helper to create a mock table response with data."""
    response = MagicMock()
    response.data = data if isinstance(data, list) else [data] if data else []
    return response
