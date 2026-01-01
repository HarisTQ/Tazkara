"""
Additional tests to boost coverage for remaining modules.
"""

import os
import tempfile
from unittest.mock import MagicMock, patch

import pytest

# =============================================================================
# Tests for src/core/auth.py - Additional Coverage
# =============================================================================


class TestExchangeAuthCode:
    """Test _exchange_auth_code function."""

    @patch.dict(
        os.environ, {"SUPABASE_URL": "https://test.supabase.co", "SUPABASE_ANON_KEY": "test-key"}
    )
    @patch("httpx.Client")
    def test_exchange_auth_code_success(self, mock_client_class: MagicMock) -> None:
        """Test successful auth code exchange."""
        from app.core.auth import _exchange_auth_code

        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "user": {"id": "user-123", "email": "test@example.com"},
            "access_token": "token",
            "refresh_token": "refresh",
        }
        mock_client.post.return_value = mock_response
        mock_client_class.return_value.__enter__ = MagicMock(return_value=mock_client)
        mock_client_class.return_value.__exit__ = MagicMock(return_value=None)

        supabase_client = MagicMock()
        result = _exchange_auth_code(supabase_client, "auth-code", "verifier")

        assert result is not None

    @patch.dict(
        os.environ, {"SUPABASE_URL": "https://test.supabase.co", "SUPABASE_ANON_KEY": "test-key"}
    )
    @patch("httpx.Client")
    def test_exchange_auth_code_failure(self, mock_client_class: MagicMock) -> None:
        """Test auth code exchange failure."""
        from app.core.auth import _exchange_auth_code

        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.status_code = 400
        mock_response.text = "Invalid code"
        mock_client.post.return_value = mock_response
        mock_client_class.return_value.__enter__ = MagicMock(return_value=mock_client)
        mock_client_class.return_value.__exit__ = MagicMock(return_value=None)

        supabase_client = MagicMock()

        with pytest.raises(Exception, match="Token exchange failed"):
            _exchange_auth_code(supabase_client, "bad-code", "verifier")

    @patch.dict(os.environ, {}, clear=True)
    def test_exchange_auth_code_no_url(self) -> None:
        """Test auth code exchange with missing SUPABASE_URL."""
        from app.core.auth import _exchange_auth_code

        supabase_client = MagicMock()

        with pytest.raises(Exception, match="SUPABASE_URL not configured"):
            _exchange_auth_code(supabase_client, "code", "verifier")


class TestSetSessionWithToken:
    """Test _set_session_with_token function."""

    def test_set_session_with_token(self) -> None:
        """Test setting session with token."""
        from app.core.auth import _set_session_with_token

        mock_client = MagicMock()
        mock_client.auth.set_session.return_value = {"session": "data"}

        _set_session_with_token(mock_client, "access-token", "refresh-token")

        mock_client.auth.set_session.assert_called_once_with("access-token", "refresh-token")


class TestUpdateUserInfoExtended:
    """Extended tests for update_user_info."""

    def test_update_user_info_with_avatar(self) -> None:
        """Test updating user info with avatar."""
        from app.core.auth import update_user_info

        mock_client = MagicMock()

        mock_auth_response = MagicMock()
        mock_auth_response.user = MagicMock(id="user-123")
        mock_client.auth.get_user.return_value = mock_auth_response

        # Mock profile check (maybe_single chain)
        mock_existing_profile = MagicMock()
        mock_existing_profile.data = {"id": "user-123", "avatar_url": None}

        # Mock update response
        mock_update_response = MagicMock()
        mock_update_response.data = [
            {"id": "user-123", "avatar_url": "https://example.com/avatar.jpg"}
        ]

        # Mock get_user_info return (final call)
        mock_profile_response = MagicMock()
        mock_profile_response.data = {
            "id": "user-123",
            "avatar_url": "https://example.com/avatar.jpg",
        }

        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.maybe_single.return_value = table_mock
        table_mock.single.return_value = table_mock
        table_mock.update.return_value = table_mock
        table_mock.execute.side_effect = [
            mock_existing_profile,  # First call: check existing profile
            mock_update_response,  # Second call: update profile
            mock_profile_response,  # Third call: get_user_info
        ]
        mock_client.table.return_value = table_mock

        user_data = {"user_metadata": {"avatar_url": "https://example.com/avatar.jpg"}}
        result = update_user_info(mock_client, "token", user_data)

        assert result["avatar_url"] == "https://example.com/avatar.jpg"

    def test_update_user_info_upsert_fails(self) -> None:
        """Test updating user info when get_user raises exception."""
        from app.core.auth import update_user_info

        mock_client = MagicMock()

        # Make auth.get_user raise an exception
        mock_client.auth.get_user.side_effect = Exception("Token invalid")

        user_data = {"user_metadata": {"display_name": "Test"}}

        with pytest.raises(Exception, match="Failed to update user info"):
            update_user_info(mock_client, "token", user_data)


# =============================================================================
# Tests for src/services/chat_service.py - Additional Coverage
# =============================================================================


class TestChatServiceChat:
    """Test chat method in ChatService."""

    @patch("app.services.chat_service.get_supabase_client")
    def test_chat_no_transcript(self, mock_get_client: MagicMock) -> None:
        """Test chat when no transcript found."""
        from app.services.chat_service import ChatService

        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        # Mock history response with no transcript
        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.single.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=None)
        mock_client.table.return_value = table_mock

        service = ChatService()
        result = service.chat("hist-123", "Hello", user_id="user-123")

        assert "error" in result
        assert result["success"] is False

    @patch("app.services.chat_service.get_supabase_client")
    def test_chat_success(self, mock_get_client: MagicMock) -> None:
        """Test successful chat."""
        from app.services.chat_service import ChatService

        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        # Mock history response
        history_mock = MagicMock()
        history_mock.data = {"recording_id": "rec-123", "transcription_id": "trans-123"}

        trans_mock = MagicMock()
        trans_mock.data = {"transcript": "This is the transcript text"}

        call_count = [0]

        def execute_side_effect():
            call_count[0] += 1
            if call_count[0] == 1:
                return history_mock
            return trans_mock

        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.single.return_value = table_mock
        table_mock.order.return_value = table_mock
        table_mock.limit.return_value = table_mock
        table_mock.insert.return_value = table_mock
        table_mock.execute.side_effect = execute_side_effect
        mock_client.table.return_value = table_mock

        service = ChatService()
        service._assistant = MagicMock()
        service._assistant.process_query.return_value = "AI response"

        result = service.chat("hist-123", "Hello", user_id="user-123")

        assert result["assistantResponse"] == "AI response"
        assert result["success"] is True

    @patch("app.services.chat_service.get_supabase_client")
    def test_save_chat_messages_error(self, mock_get_client: MagicMock) -> None:
        """Test saving chat messages with error."""
        from app.services.chat_service import ChatService

        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.table.side_effect = Exception("DB error")

        service = ChatService()
        # Should not raise, just log error
        service._save_chat_messages("hist", "user", "msg", "response")

    @patch("app.services.chat_service.get_supabase_client")
    def test_get_chat_messages_error(self, mock_get_client: MagicMock) -> None:
        """Test getting chat messages with error."""
        from app.services.chat_service import ChatService

        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.table.side_effect = Exception("DB error")

        service = ChatService()
        result = service.get_chat_messages("hist-123")

        assert result == []

    @patch("app.services.chat_service.get_supabase_client")
    def test_delete_chat_messages_error(self, mock_get_client: MagicMock) -> None:
        """Test deleting chat messages with error."""
        from app.services.chat_service import ChatService

        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.table.side_effect = Exception("DB error")

        service = ChatService()
        result = service.delete_chat_messages("hist-123")

        assert result is False


# =============================================================================
# Tests for src/services/storage_service.py - Additional Coverage
# =============================================================================


class TestStorageServiceExtended2:
    """Extended tests for StorageService."""

    @patch("app.services.storage_service.get_supabase_client")
    def test_ensure_bucket_exists_empty_list(self, mock_get_client: MagicMock) -> None:
        """Test ensure bucket exists with empty bucket list."""
        from app.services.storage_service import StorageService

        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.storage.list_buckets.return_value = None

        service = StorageService()
        result = service.ensure_bucket_exists()

        assert result is True

    @patch("app.services.storage_service.get_supabase_client")
    def test_ensure_bucket_exists_create_fails(self, mock_get_client: MagicMock) -> None:
        """Test ensure bucket exists when creation fails."""
        from fastapi import HTTPException

        from app.services.storage_service import StorageService

        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.storage.list_buckets.return_value = [{"name": "other"}]
        mock_client.storage.create_bucket.side_effect = Exception("Creation failed")

        service = StorageService()

        with pytest.raises(HTTPException):
            service.ensure_bucket_exists()

    @patch("app.services.storage_service.get_supabase_client")
    def test_ensure_bucket_exists_already_exists(self, mock_get_client: MagicMock) -> None:
        """Test ensure bucket exists when it already exists."""
        from app.services.storage_service import StorageService

        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.storage.list_buckets.return_value = [{"name": "other"}]
        mock_client.storage.create_bucket.side_effect = Exception("already exists")

        service = StorageService()
        result = service.ensure_bucket_exists()

        assert result is True

    @patch("app.services.storage_service.get_supabase_client")
    def test_upload_file_success(self, mock_get_client: MagicMock) -> None:
        """Test successful file upload."""
        from app.services.storage_service import StorageService

        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        # Mock list_buckets
        mock_client.storage.list_buckets.return_value = [{"name": "recordings"}]

        # Mock storage upload
        mock_bucket = MagicMock()
        mock_bucket.upload.return_value = None
        mock_bucket.get_public_url.return_value = "https://example.com/file.wav"
        mock_client.storage.from_.return_value = mock_bucket

        # Mock table insert
        table_mock = MagicMock()
        table_mock.insert.return_value = table_mock
        table_mock.execute.return_value = MagicMock(
            data=[{"id": "rec-123", "filename": "test.wav"}]
        )
        mock_client.table.return_value = table_mock

        service = StorageService()
        result = service.upload_file(b"\x00" * 1000, "test.wav", "audio/wav")

        assert "id" in result

    @patch("app.services.storage_service.get_supabase_client")
    def test_download_file_with_read(self, mock_get_client: MagicMock) -> None:
        """Test downloading file that returns readable object."""
        from app.services.storage_service import StorageService

        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        # Mock file-like object
        mock_file = MagicMock()
        mock_file.read.return_value = b"file content"

        mock_bucket = MagicMock()
        mock_bucket.download.return_value = mock_file
        mock_client.storage.from_.return_value = mock_bucket

        service = StorageService()
        result = service.download_file("path/to/file.wav")

        assert result == b"file content"

    @patch("app.services.storage_service.get_supabase_client")
    def test_download_file_dict_response(self, mock_get_client: MagicMock) -> None:
        """Test downloading file that returns dict with data key."""
        from app.services.storage_service import StorageService

        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        mock_bucket = MagicMock()
        mock_bucket.download.return_value = {"data": b"file content"}
        mock_client.storage.from_.return_value = mock_bucket

        service = StorageService()
        result = service.download_file("path/to/file.wav")

        assert result == b"file content"


# =============================================================================
# Tests for src/services/transcription_service.py - Additional Coverage
# =============================================================================


class TestTranscriptionServiceExtended2:
    """Extended tests for TranscriptionService."""

    @patch("app.services.transcription_service.get_supabase_client")
    @patch("app.services.storage_service.storage_service")
    def test_transcribe_recording_success(
        self, mock_storage: MagicMock, mock_get_client: MagicMock
    ) -> None:
        """Test transcribing a recording successfully."""
        from app.services.transcription_service import TranscriptionService

        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        # Mock recording response
        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.single.return_value = table_mock
        table_mock.execute.return_value = MagicMock(
            data={
                "id": "rec-123",
                "filename": "test.wav",
                "storage_path": "path/to/file.wav",
                "content_type": "audio/wav",
                "detected_language": "ur-PK",
            }
        )
        mock_client.table.return_value = table_mock

        # Mock storage download
        mock_storage.download_file.return_value = b"\x00" * 1000

        service = TranscriptionService()

        with patch.object(service, "transcribe_from_bytes") as mock_transcribe:
            mock_transcribe.return_value = {
                "transcript": "Test transcript",
                "detected_language": "ur-PK",
            }

            result = service.transcribe_recording("rec-123")

            assert result["transcript"] == "Test transcript"

    @patch("app.services.transcription_service.get_supabase_client")
    def test_transcribe_recording_not_found(self, mock_get_client: MagicMock) -> None:
        """Test transcribing a recording that doesn't exist."""
        from app.services.transcription_service import TranscriptionService

        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.single.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=None)
        mock_client.table.return_value = table_mock

        service = TranscriptionService()

        with pytest.raises(ValueError, match="not found"):
            service.transcribe_recording("unknown-id")

    @patch("app.core.transcribe.detect_language")
    def test_detect_language(self, mock_detect: MagicMock) -> None:
        """Test detecting language."""
        from app.services.transcription_service import TranscriptionService

        mock_detect.return_value = "ur-PK"

        service = TranscriptionService()
        result = service.detect_language("/path/to/file.wav", region="asia-south")

        assert result == "ur-PK"


# =============================================================================
# Tests for src/services/auth_service.py - Additional Coverage
# =============================================================================


class TestAuthServiceExtended2:
    """Extended tests for AuthService."""

    @patch("app.services.auth_service.get_supabase_client")
    @patch("app.core.auth.handle_oauth_callback")
    def test_handle_callback_with_db_redirect(
        self, mock_callback: MagicMock, mock_get_client: MagicMock
    ) -> None:
        """Test handle callback with redirect from database."""
        from app.services.auth_service import AuthService

        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_callback.return_value = {"authenticated": True}

        # Mock PKCE data retrieval
        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.single.return_value = table_mock
        table_mock.delete.return_value = table_mock
        table_mock.execute.return_value = MagicMock(
            data={"code_verifier": "verifier", "frontend_redirect": "http://app.com"}
        )
        mock_client.table.return_value = table_mock

        service = AuthService()
        result = service.handle_callback(code="auth-code", code_verifier=None, state="state-123")

        assert result["authenticated"] is True
        assert result["frontend_redirect"] == "http://app.com"


# =============================================================================
# Tests for src/core/dictate.py - Additional Coverage
# =============================================================================


class TestDictateExtended2:
    """Extended tests for dictate module."""

    @patch("app.core.dictate.transcribe")
    def test_dictate_from_file_with_original_filename(self, mock_transcribe: MagicMock) -> None:
        """Test dictation with original filename."""
        from app.core.dictate import dictate_from_file

        mock_transcribe.return_value = {
            "transcript": "Test",
            "detected_language": "en-US",
            "language_name": "English",
            "confidence": 0.95,
        }

        mock_client = MagicMock()

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 1000)
            temp_path = f.name

        try:
            result = dictate_from_file(
                temp_path,
                mock_client,
                save_to_storage=False,
                original_filename="original.wav",
            )

            assert result["transcript"] == "Test"
        finally:
            os.unlink(temp_path)


# =============================================================================
# Tests for src/core/transcription_orchestrator.py - Additional Coverage
# =============================================================================


class TestOrchestratorExtended2:
    """Extended tests for transcription orchestrator."""

    def test_transcription_provider_invalid(self) -> None:
        """Test invalid transcription provider."""
        from app.core.transcription_orchestrator import TranscriptionOrchestrator

        orch = TranscriptionOrchestrator()

        with pytest.raises(ValueError, match="not supported"):
            orch.get_provider("invalid_provider")  # type: ignore

    @patch.object(
        __import__(
            "app.core.transcription_orchestrator", fromlist=["GoogleSpeechProvider"]
        ).GoogleSpeechProvider,
        "is_available",
        return_value=False,
    )
    @patch.object(
        __import__(
            "app.core.transcription_orchestrator", fromlist=["OpenAIWhisperProvider"]
        ).OpenAIWhisperProvider,
        "is_available",
        return_value=False,
    )
    def test_transcribe_all_providers_fail(
        self, mock_whisper: MagicMock, mock_google: MagicMock
    ) -> None:
        """Test transcription when all providers fail."""
        from app.core.transcription_orchestrator import TranscriptionOrchestrator

        orch = TranscriptionOrchestrator()

        with pytest.raises(ValueError, match="not available"):
            orch.transcribe("/path/to/file.wav")


# =============================================================================
# Tests for src/routes - Additional Coverage
# =============================================================================


class TestAuthRoutesExtended:
    """Extended tests for auth routes."""

    def test_login_initiates_oauth(self, mock_env_vars: None) -> None:
        """Test login endpoint initiates OAuth."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.auth_service.auth_service.initiate_login") as mock_login:
                mock_login.return_value = {
                    "oauth_url": "https://oauth.google.com",
                    "state": "state-123",
                }

                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from fastapi.testclient import TestClient

                from app.main import app

                with TestClient(app) as client:
                    response = client.get("/api/auth/login")

                    assert response.status_code == 200


# =============================================================================
# Tests for edge cases
# =============================================================================


class TestEdgeCases:
    """Test edge cases across modules."""

    def test_history_data_with_all_none_fields(self) -> None:
        """Test building history data with all None optional fields."""
        from app.core.history import _build_history_data

        result = _build_history_data(
            "user-123",
            "rec-123",
            {
                "transcription_id": None,
                "title": None,
                "summary": None,
                "full_text": None,
            },
        )

        assert "user_id" in result
        assert "recording_id" in result
        assert "transcription_id" not in result
        assert "title" not in result
