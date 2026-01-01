"""
Extended tests for src/services/ - All Service Modules.
"""

# import os
# import tempfile
# from typing import Any, Dict
from unittest.mock import MagicMock, patch

from app.services.auth_service import AuthService, auth_service
from app.services.chat_service import ChatService, chat_service
from app.services.history_service import HistoryService, history_service
from app.services.storage_service import StorageService, storage_service
from app.services.transcription_service import TranscriptionService, transcription_service

# from fastapi import UploadFile


class TestAuthServiceExtended:
    """Extended tests for AuthService."""

    def test_singleton_instance(self) -> None:
        """Test auth_service is a singleton."""
        assert auth_service is not None
        assert isinstance(auth_service, AuthService)

    @patch("app.services.auth_service.get_supabase_client")
    def test_store_pkce_verifier(self, mock_get_client: MagicMock) -> None:
        """Test storing PKCE verifier."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        table_mock = MagicMock()
        table_mock.upsert.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=[{}])
        mock_client.table.return_value = table_mock

        service = AuthService()
        service.store_pkce_verifier("state-123", "verifier-456", "http://frontend.com")

        mock_client.table.assert_called_with("pkce_storage")

    @patch("app.services.auth_service.get_supabase_client")
    def test_store_pkce_verifier_error(self, mock_get_client: MagicMock) -> None:
        """Test storing PKCE verifier with error."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.table.side_effect = Exception("DB error")

        service = AuthService()
        # Should not raise, just log error
        service.store_pkce_verifier("state", "verifier")

    @patch("app.services.auth_service.get_supabase_client")
    def test_get_pkce_data_success(self, mock_get_client: MagicMock) -> None:
        """Test getting PKCE data successfully."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.single.return_value = table_mock
        table_mock.delete.return_value = table_mock
        table_mock.execute.return_value = MagicMock(
            data={"code_verifier": "verifier-123", "frontend_redirect": "http://app.com"}
        )
        mock_client.table.return_value = table_mock

        service = AuthService()
        verifier, redirect = service.get_pkce_data("state-123")

        assert verifier == "verifier-123"
        assert redirect == "http://app.com"

    @patch("app.services.auth_service.get_supabase_client")
    def test_get_pkce_data_not_found(self, mock_get_client: MagicMock) -> None:
        """Test getting PKCE data when not found."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.single.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=None)
        mock_client.table.return_value = table_mock

        service = AuthService()
        verifier, redirect = service.get_pkce_data("unknown-state")

        assert verifier is None
        assert redirect is None

    @patch("app.services.auth_service.get_supabase_client")
    @patch("app.core.auth.get_google_oauth_url")
    def test_initiate_login(self, mock_oauth_url: MagicMock, mock_get_client: MagicMock) -> None:
        """Test initiating OAuth login."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_oauth_url.return_value = {
            "oauth_url": "https://oauth.google.com",
            "code_verifier": "verifier-123",
        }

        table_mock = MagicMock()
        table_mock.upsert.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=[{}])
        mock_client.table.return_value = table_mock

        service = AuthService()
        result = service.initiate_login("http://callback.com")

        assert "oauth_url" in result
        assert "state" in result

    @patch("app.services.auth_service.get_supabase_client")
    @patch("app.core.auth.verify_token")
    def test_verify_token(self, mock_verify: MagicMock, mock_get_client: MagicMock) -> None:
        """Test token verification."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_verify.return_value = {"valid": True, "user": {"id": "user-123"}}

        service = AuthService()
        result = service.verify_token("test-token")

        assert result["valid"] is True

    @patch("app.services.auth_service.get_supabase_client")
    @patch("app.core.auth.get_user_info")
    def test_get_user_info(self, mock_user_info: MagicMock, mock_get_client: MagicMock) -> None:
        """Test getting user info."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_user_info.return_value = {"id": "user-123", "email": "test@example.com"}

        service = AuthService()
        result = service.get_user_info("test-token")

        assert result["id"] == "user-123"

    @patch("app.services.auth_service.get_supabase_client")
    @patch("app.core.auth.sign_out")
    def test_sign_out(self, mock_sign_out: MagicMock, mock_get_client: MagicMock) -> None:
        """Test signing out."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_sign_out.return_value = {"success": True}

        service = AuthService()
        result = service.sign_out("test-token")

        assert result["success"] is True

    @patch("app.services.auth_service.get_supabase_client")
    @patch("app.core.auth.refresh_session")
    def test_refresh_session(self, mock_refresh: MagicMock, mock_get_client: MagicMock) -> None:
        """Test refreshing session."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_refresh.return_value = {"access_token": "new-token"}

        service = AuthService()
        result = service.refresh_session("refresh-token")

        assert result["access_token"] == "new-token"

    def test_get_user_id_from_token_no_auth(self) -> None:
        """Test getting user ID with no authorization."""
        service = AuthService()
        result = service.get_user_id_from_token(None)
        assert result is None

    @patch.object(AuthService, "verify_token")
    def test_get_user_id_from_token_valid(self, mock_verify: MagicMock) -> None:
        """Test getting user ID from valid token."""
        mock_verify.return_value = {"valid": True, "user": {"id": "user-123"}}

        service = AuthService()
        result = service.get_user_id_from_token("Bearer test-token")

        assert result == "user-123"

    @patch.object(AuthService, "verify_token")
    def test_get_user_id_from_token_invalid(self, mock_verify: MagicMock) -> None:
        """Test getting user ID from invalid token."""
        mock_verify.return_value = {"valid": False}

        service = AuthService()
        result = service.get_user_id_from_token("Bearer bad-token")

        assert result is None

    @patch.object(AuthService, "verify_token")
    def test_get_user_id_from_token_exception(self, mock_verify: MagicMock) -> None:
        """Test getting user ID with exception."""
        mock_verify.side_effect = Exception("Token error")

        service = AuthService()
        result = service.get_user_id_from_token("Bearer test-token")

        assert result is None


class TestChatServiceExtended:
    """Extended tests for ChatService."""

    def test_singleton_instance(self) -> None:
        """Test chat_service is a singleton."""
        assert chat_service is not None
        assert isinstance(chat_service, ChatService)

    def test_assistant_lazy_load(self) -> None:
        """Test assistant is lazily loaded."""
        service = ChatService()
        assert service._assistant is None

    @patch("app.services.chat_service.get_supabase_client")
    def test_get_transcript_for_history_success(self, mock_get_client: MagicMock) -> None:
        """Test getting transcript successfully."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        # Mock history response
        history_mock = MagicMock()
        history_mock.data = {"recording_id": "rec-123", "transcription_id": "trans-123"}

        # Mock transcription response
        trans_mock = MagicMock()
        trans_mock.data = {"transcript": "Test transcript"}

        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.single.return_value = table_mock
        table_mock.order.return_value = table_mock
        table_mock.limit.return_value = table_mock

        # Return different mocks for different tables
        call_count = [0]

        def execute_side_effect():
            call_count[0] += 1
            if call_count[0] == 1:
                return history_mock
            return trans_mock

        table_mock.execute.side_effect = execute_side_effect
        mock_client.table.return_value = table_mock

        service = ChatService()
        result = service.get_transcript_for_history("hist-123")

        assert result == "Test transcript"

    @patch("app.services.chat_service.get_supabase_client")
    def test_get_transcript_for_history_no_history(self, mock_get_client: MagicMock) -> None:
        """Test getting transcript when history not found."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.single.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=None)
        mock_client.table.return_value = table_mock

        service = ChatService()
        result = service.get_transcript_for_history("unknown")

        assert result is None

    @patch("app.services.chat_service.get_supabase_client")
    def test_get_chat_messages(self, mock_get_client: MagicMock) -> None:
        """Test getting chat messages."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.order.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=[{"id": "msg-1", "content": "Hello"}])
        mock_client.table.return_value = table_mock

        service = ChatService()
        result = service.get_chat_messages("hist-123")

        assert len(result) == 1
        assert result[0]["content"] == "Hello"

    @patch("app.services.chat_service.get_supabase_client")
    def test_delete_chat_messages(self, mock_get_client: MagicMock) -> None:
        """Test deleting chat messages."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        table_mock = MagicMock()
        table_mock.delete.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=[])
        mock_client.table.return_value = table_mock

        service = ChatService()
        result = service.delete_chat_messages("hist-123")

        assert result is True


class TestHistoryServiceExtended:
    """Extended tests for HistoryService."""

    def test_singleton_instance(self) -> None:
        """Test history_service is a singleton."""
        assert history_service is not None
        assert isinstance(history_service, HistoryService)

    @patch("app.services.history_service.get_supabase_client")
    def test_get_all(self, mock_get_client: MagicMock) -> None:
        """Test getting all history entries."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.order.return_value = table_mock
        table_mock.limit.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=[{"id": "hist-1"}, {"id": "hist-2"}])
        mock_client.table.return_value = table_mock

        service = HistoryService()
        result = service.get_all("user-123", limit=10)

        assert len(result) == 2

    @patch("app.services.history_service.get_supabase_client")
    def test_get_all_error(self, mock_get_client: MagicMock) -> None:
        """Test getting all history entries with error."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.table.side_effect = Exception("DB error")

        service = HistoryService()
        result = service.get_all("user-123")

        assert result == []

    @patch("app.services.history_service.get_supabase_client")
    @patch("app.core.history.get_history_entry")
    def test_get_by_id(self, mock_get_entry: MagicMock, mock_get_client: MagicMock) -> None:
        """Test getting history by ID."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_get_entry.return_value = {"id": "hist-123", "title": "Test"}

        service = HistoryService()
        result = service.get_by_id("hist-123", "user-123")

        assert result is not None
        assert result["id"] == "hist-123"

    @patch("app.services.history_service.get_supabase_client")
    @patch("app.core.history.create_history_entry")
    def test_create(self, mock_create: MagicMock, mock_get_client: MagicMock) -> None:
        """Test creating history entry."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_create.return_value = {"id": "new-hist", "title": "New Entry"}

        service = HistoryService()
        result = service.create("user-123", "rec-123", title="New Entry")

        assert result is not None
        assert result["id"] == "new-hist"

    @patch("app.services.history_service.get_supabase_client")
    @patch("app.core.history.delete_history_entry")
    def test_delete(self, mock_delete: MagicMock, mock_get_client: MagicMock) -> None:
        """Test deleting history entry."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_delete.return_value = True

        service = HistoryService()
        result = service.delete("hist-123", "user-123")

        assert result is True

    @patch("app.services.history_service.get_supabase_client")
    @patch("app.core.history.update_history_with_transcription")
    def test_update_with_transcription(
        self, mock_update: MagicMock, mock_get_client: MagicMock
    ) -> None:
        """Test updating history with transcription."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_update.return_value = {"id": "hist-123"}

        service = HistoryService()
        result = service.update_with_transcription("rec-123", "user-123", "trans-123", "Full text")

        assert result is True


class TestStorageServiceExtended:
    """Extended tests for StorageService."""

    def test_singleton_instance(self) -> None:
        """Test storage_service is a singleton."""
        assert storage_service is not None
        assert isinstance(storage_service, StorageService)

    def test_check_bucket_in_list_with_name(self) -> None:
        """Test checking bucket in list with name attribute."""
        service = StorageService()

        bucket = MagicMock()
        bucket.name = "recordings"
        bucket.id = "bucket-id"

        result = service._check_bucket_in_list(bucket, "recordings")
        assert result is True

    def test_check_bucket_in_list_with_dict(self) -> None:
        """Test checking bucket in list with dict."""
        service = StorageService()

        bucket = {"name": "recordings", "id": "bucket-id"}

        result = service._check_bucket_in_list(bucket, "recordings")
        assert result is True

    def test_check_bucket_in_list_with_string(self) -> None:
        """Test checking bucket in list with string."""
        service = StorageService()

        result = service._check_bucket_in_list("recordings", "recordings")
        assert result is True

    def test_find_bucket_in_response_list(self) -> None:
        """Test finding bucket in list response."""
        service = StorageService()

        buckets = [{"name": "other"}, {"name": "recordings"}]

        result = service._find_bucket_in_response(buckets, "recordings")
        assert result is True

    def test_find_bucket_in_response_not_found(self) -> None:
        """Test not finding bucket in response."""
        service = StorageService()

        buckets = [{"name": "other"}]

        result = service._find_bucket_in_response(buckets, "recordings")
        assert result is False

    @patch("app.services.storage_service.get_supabase_client")
    def test_download_file_bytes(self, mock_get_client: MagicMock) -> None:
        """Test downloading file that returns bytes."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        mock_bucket = MagicMock()
        mock_bucket.download.return_value = b"file content"
        mock_client.storage.from_.return_value = mock_bucket

        service = StorageService()
        result = service.download_file("path/to/file.wav")

        assert result == b"file content"

    @patch("app.services.storage_service.get_supabase_client")
    def test_delete_file(self, mock_get_client: MagicMock) -> None:
        """Test deleting a file."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        mock_bucket = MagicMock()
        mock_client.storage.from_.return_value = mock_bucket

        service = StorageService()
        result = service.delete_file("path/to/file.wav")

        assert result is True
        mock_bucket.remove.assert_called_once()

    @patch("app.services.storage_service.get_supabase_client")
    def test_get_public_url(self, mock_get_client: MagicMock) -> None:
        """Test getting public URL."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        mock_bucket = MagicMock()
        mock_bucket.get_public_url.return_value = "https://example.com/file.wav"
        mock_client.storage.from_.return_value = mock_bucket

        service = StorageService()
        result = service.get_public_url("path/to/file.wav")

        assert result == "https://example.com/file.wav"


class TestTranscriptionServiceExtended:
    """Extended tests for TranscriptionService."""

    def test_singleton_instance(self) -> None:
        """Test transcription_service is a singleton."""
        assert transcription_service is not None
        assert isinstance(transcription_service, TranscriptionService)

    @patch("app.core.transcribe.transcribe")
    def test_transcribe_file(self, mock_transcribe: MagicMock) -> None:
        """Test transcribing a file."""
        mock_transcribe.return_value = {
            "transcript": "Test text",
            "detected_language": "en-US",
            "confidence": 0.95,
        }

        service = TranscriptionService()
        result = service.transcribe_file("/path/to/file.wav", language_code="en-US")

        assert result["transcript"] == "Test text"

    @patch("app.core.transcribe.detect_language")
    @patch("app.core.transcribe.transcribe")
    def test_transcribe_file_auto_detect(
        self, mock_transcribe: MagicMock, mock_detect: MagicMock
    ) -> None:
        """Test transcribing with auto-detect."""
        mock_detect.return_value = "ur-PK"
        mock_transcribe.return_value = {
            "transcript": "Test",
            "detected_language": "ur-PK",
            "confidence": 0.9,
        }

        service = TranscriptionService()
        result = service.transcribe_file("/path/to/file.wav", auto_detect=True)

        assert result["detected_language"] == "ur-PK"

    @patch("app.core.transcription_orchestrator.transcribe")
    def test_transcribe_with_provider(self, mock_transcribe: MagicMock) -> None:
        """Test transcribing with orchestrator."""
        mock_transcribe.return_value = {
            "transcript": "Test",
            "provider": "google",
        }

        service = TranscriptionService()
        result = service.transcribe_with_provider("/path/to/file.wav", provider="google")

        assert result["provider"] == "google"

    def test_get_supported_languages(self) -> None:
        """Test getting supported languages."""
        service = TranscriptionService()
        result = service.get_supported_languages()

        assert isinstance(result, dict)
        assert "en-US" in result

    def test_get_language_codes(self) -> None:
        """Test getting language codes."""
        service = TranscriptionService()
        result = service.get_language_codes()

        assert isinstance(result, list)
        assert "en-US" in result

    def test_get_available_providers(self) -> None:
        """Test getting available providers."""
        service = TranscriptionService()
        result = service.get_available_providers()

        assert isinstance(result, list)

    def test_get_provider_info(self) -> None:
        """Test getting provider info."""
        service = TranscriptionService()
        result = service.get_provider_info()

        assert isinstance(result, dict)
        assert "google" in result
