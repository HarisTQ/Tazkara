"""
Tests for all services in src/services/.
"""

from typing import Any, Dict
from unittest.mock import MagicMock, patch

# ==============================================================================
# AUTH SERVICE TESTS
# ==============================================================================


class TestAuthService:
    """Tests for AuthService."""

    def test_store_pkce_verifier(self, mock_env_vars: None) -> None:
        """Test storing PKCE verifier."""
        with patch("app.services.auth_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            table_mock = MagicMock()
            table_mock.upsert.return_value = table_mock
            table_mock.execute.return_value = MagicMock()
            mock_client.table.return_value = table_mock
            mock_get_client.return_value = mock_client

            from app.services.auth_service import AuthService

            service = AuthService()
            service.store_pkce_verifier("test-state", "test-verifier", "https://app.com")

            mock_client.table.assert_called_with("pkce_storage")
            table_mock.upsert.assert_called_once()

    def test_get_pkce_data(self, mock_env_vars: None) -> None:
        """Test getting PKCE data."""
        with patch("app.services.auth_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            table_mock = MagicMock()
            table_mock.select.return_value = table_mock
            table_mock.eq.return_value = table_mock
            table_mock.single.return_value = table_mock
            table_mock.delete.return_value = table_mock
            table_mock.execute.return_value = MagicMock(
                data={"code_verifier": "test-verifier", "frontend_redirect": "https://app.com"}
            )
            mock_client.table.return_value = table_mock
            mock_get_client.return_value = mock_client

            from app.services.auth_service import AuthService

            service = AuthService()
            verifier, redirect = service.get_pkce_data("test-state")

            assert verifier == "test-verifier"
            assert redirect == "https://app.com"

    def test_get_user_id_from_token_valid(self, mock_env_vars: None) -> None:
        """Test getting user ID from valid token."""
        with patch("app.services.auth_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.core.auth.verify_token") as mock_verify:
                mock_verify.return_value = {
                    "valid": True,
                    "user": {"id": "test-user-id"},
                }

                from app.services.auth_service import AuthService

                service = AuthService()
                user_id = service.get_user_id_from_token("Bearer test-token")

                assert user_id == "test-user-id"

    def test_get_user_id_from_token_invalid(self, mock_env_vars: None) -> None:
        """Test getting user ID from invalid token."""
        with patch("app.services.auth_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.core.auth.verify_token") as mock_verify:
                mock_verify.return_value = {"valid": False}

                from app.services.auth_service import AuthService

                service = AuthService()
                user_id = service.get_user_id_from_token("Bearer invalid-token")

                assert user_id is None

    def test_get_user_id_from_token_none(self, mock_env_vars: None) -> None:
        """Test getting user ID when no token provided."""
        from app.services.auth_service import AuthService

        service = AuthService()
        user_id = service.get_user_id_from_token(None)

        assert user_id is None


# ==============================================================================
# CHAT SERVICE TESTS
# ==============================================================================


class TestChatService:
    """Tests for ChatService."""

    def test_get_transcript_for_history_from_transcriptions(self, mock_env_vars: None) -> None:
        """Test getting transcript from transcriptions table."""
        with patch("app.services.chat_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()

            # History query
            history_mock = MagicMock()
            history_mock.select.return_value = history_mock
            history_mock.eq.return_value = history_mock
            history_mock.single.return_value = history_mock
            history_mock.execute.return_value = MagicMock(
                data={"recording_id": "rec-1", "transcription_id": "trans-1"}
            )

            # Transcription query
            trans_mock = MagicMock()
            trans_mock.select.return_value = trans_mock
            trans_mock.eq.return_value = trans_mock
            trans_mock.single.return_value = trans_mock
            trans_mock.execute.return_value = MagicMock(data={"transcript": "Test transcript text"})

            def table_side_effect(name: str) -> MagicMock:
                if name == "history_log":
                    return history_mock
                return trans_mock

            mock_client.table.side_effect = table_side_effect
            mock_get_client.return_value = mock_client

            from app.services.chat_service import ChatService

            service = ChatService()
            transcript = service.get_transcript_for_history("test-history-id")

            assert transcript == "Test transcript text"

    def test_get_transcript_for_history_not_found(self, mock_env_vars: None) -> None:
        """Test getting transcript when history not found."""
        with patch("app.services.chat_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            table_mock = MagicMock()
            table_mock.select.return_value = table_mock
            table_mock.eq.return_value = table_mock
            table_mock.single.return_value = table_mock
            table_mock.execute.return_value = MagicMock(data=None)
            mock_client.table.return_value = table_mock
            mock_get_client.return_value = mock_client

            from app.services.chat_service import ChatService

            service = ChatService()
            transcript = service.get_transcript_for_history("non-existent-id")

            assert transcript is None

    def test_chat_no_transcript(self, mock_env_vars: None) -> None:
        """Test chat when no transcript is available."""
        with patch("app.services.chat_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            table_mock = MagicMock()
            table_mock.select.return_value = table_mock
            table_mock.eq.return_value = table_mock
            table_mock.single.return_value = table_mock
            table_mock.execute.return_value = MagicMock(data=None)
            mock_client.table.return_value = table_mock
            mock_get_client.return_value = mock_client

            from app.services.chat_service import ChatService

            service = ChatService()
            result = service.chat("test-history-id", "What was discussed?")

            assert "error" in result

    def test_get_chat_messages(self, mock_env_vars: None) -> None:
        """Test getting chat messages."""
        with patch("app.services.chat_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            table_mock = MagicMock()
            table_mock.select.return_value = table_mock
            table_mock.eq.return_value = table_mock
            table_mock.order.return_value = table_mock
            table_mock.execute.return_value = MagicMock(data=[{"role": "user", "content": "Hello"}])
            mock_client.table.return_value = table_mock
            mock_get_client.return_value = mock_client

            from app.services.chat_service import ChatService

            service = ChatService()
            messages = service.get_chat_messages("test-history-id")

            assert len(messages) == 1
            assert messages[0]["role"] == "user"

    def test_delete_chat_messages(self, mock_env_vars: None) -> None:
        """Test deleting chat messages."""
        with patch("app.services.chat_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            table_mock = MagicMock()
            table_mock.delete.return_value = table_mock
            table_mock.eq.return_value = table_mock
            table_mock.execute.return_value = MagicMock()
            mock_client.table.return_value = table_mock
            mock_get_client.return_value = mock_client

            from app.services.chat_service import ChatService

            service = ChatService()
            result = service.delete_chat_messages("test-history-id")

            assert result is True


# ==============================================================================
# HISTORY SERVICE TESTS
# ==============================================================================


class TestHistoryService:
    """Tests for HistoryService."""

    def test_get_all(self, mock_env_vars: None, sample_history_data: Dict[str, Any]) -> None:
        """Test getting all history entries."""
        with patch("app.services.history_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            table_mock = MagicMock()
            table_mock.select.return_value = table_mock
            table_mock.eq.return_value = table_mock
            table_mock.order.return_value = table_mock
            table_mock.limit.return_value = table_mock
            table_mock.execute.return_value = MagicMock(data=[sample_history_data])
            mock_client.table.return_value = table_mock
            mock_get_client.return_value = mock_client

            from app.services.history_service import HistoryService

            service = HistoryService()
            entries = service.get_all("test-user-id")

            assert len(entries) == 1
            assert entries[0]["id"] == sample_history_data["id"]

    def test_get_by_id(self, mock_env_vars: None, sample_history_data: Dict[str, Any]) -> None:
        """Test getting history entry by ID."""
        with patch("app.services.history_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.core.history.get_history_entry") as mock_get:
                mock_get.return_value = sample_history_data

                from app.services.history_service import HistoryService

                service = HistoryService()
                entry = service.get_by_id("test-history-id", "test-user-id")

                assert entry == sample_history_data

    def test_create(self, mock_env_vars: None, sample_history_data: Dict[str, Any]) -> None:
        """Test creating history entry."""
        with patch("app.services.history_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.core.history.create_history_entry") as mock_create:
                mock_create.return_value = sample_history_data

                from app.services.history_service import HistoryService

                service = HistoryService()
                entry = service.create("test-user-id", "test-recording-id", "Title")

                assert entry == sample_history_data

    def test_delete(self, mock_env_vars: None) -> None:
        """Test deleting history entry."""
        with patch("app.services.history_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.core.history.delete_history_entry") as mock_delete:
                mock_delete.return_value = True

                from app.services.history_service import HistoryService

                service = HistoryService()
                result = service.delete("test-history-id", "test-user-id")

                assert result is True


# ==============================================================================
# STORAGE SERVICE TESTS
# ==============================================================================


class TestStorageService:
    """Tests for StorageService."""

    def test_ensure_bucket_exists(self, mock_env_vars: None) -> None:
        """Test ensuring bucket exists."""
        with patch("app.services.storage_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_client.storage.list_buckets.return_value = [
                {"name": "recordings", "id": "recordings"}
            ]
            mock_get_client.return_value = mock_client

            from app.services.storage_service import StorageService

            service = StorageService()
            result = service.ensure_bucket_exists()

            assert result is True

    def test_upload_file(self, mock_env_vars: None, sample_audio_bytes: bytes) -> None:
        """Test uploading file."""
        with patch("app.services.storage_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_client.storage.list_buckets.return_value = [{"name": "recordings"}]

            storage_mock = MagicMock()
            storage_mock.upload.return_value = {"path": "test-path.wav"}
            storage_mock.get_public_url.return_value = "https://test.com/test.wav"
            mock_client.storage.from_.return_value = storage_mock

            table_mock = MagicMock()
            table_mock.insert.return_value = table_mock
            table_mock.execute.return_value = MagicMock(
                data=[{"id": "file-id", "filename": "test.wav"}]
            )
            mock_client.table.return_value = table_mock

            mock_get_client.return_value = mock_client

            from app.services.storage_service import StorageService

            service = StorageService()
            result = service.upload_file(sample_audio_bytes, "test.wav")

            assert "id" in result

    def test_download_file(self, mock_env_vars: None) -> None:
        """Test downloading file."""
        with patch("app.services.storage_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()

            storage_mock = MagicMock()
            storage_mock.download.return_value = b"audio-bytes"
            mock_client.storage.from_.return_value = storage_mock

            mock_get_client.return_value = mock_client

            from app.services.storage_service import StorageService

            service = StorageService()
            result = service.download_file("test-path.wav")

            assert result == b"audio-bytes"

    def test_delete_file(self, mock_env_vars: None) -> None:
        """Test deleting file."""
        with patch("app.services.storage_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()

            storage_mock = MagicMock()
            storage_mock.remove.return_value = None
            mock_client.storage.from_.return_value = storage_mock

            mock_get_client.return_value = mock_client

            from app.services.storage_service import StorageService

            service = StorageService()
            result = service.delete_file("test-path.wav")

            assert result is True

    def test_get_public_url(self, mock_env_vars: None) -> None:
        """Test getting public URL."""
        with patch("app.services.storage_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()

            storage_mock = MagicMock()
            storage_mock.get_public_url.return_value = "https://test.com/test.wav"
            mock_client.storage.from_.return_value = storage_mock

            mock_get_client.return_value = mock_client

            from app.services.storage_service import StorageService

            service = StorageService()
            result = service.get_public_url("test-path.wav")

            assert result == "https://test.com/test.wav"


# ==============================================================================
# TRANSCRIPTION SERVICE TESTS
# ==============================================================================


class TestTranscriptionService:
    """Tests for TranscriptionService."""

    def test_transcribe_file(self, mock_env_vars: None) -> None:
        """Test transcribing file."""
        with patch("app.core.transcribe.transcribe") as mock_transcribe:
            mock_transcribe.return_value = {
                "transcript": "Test transcript",
                "detected_language": "en-US",
                "confidence": 0.95,
            }

            from app.services.transcription_service import TranscriptionService

            service = TranscriptionService()
            result = service.transcribe_file("test.wav", language_code="en-US")

            assert result["transcript"] == "Test transcript"

    def test_transcribe_file_auto_detect(self, mock_env_vars: None) -> None:
        """Test transcribing file with auto detection."""
        with patch("app.core.transcribe.detect_language") as mock_detect:
            mock_detect.return_value = "ur-PK"

            with patch("app.core.transcribe.transcribe") as mock_transcribe:
                mock_transcribe.return_value = {
                    "transcript": "Urdu transcript",
                    "detected_language": "ur-PK",
                    "confidence": 0.90,
                }

                from app.services.transcription_service import TranscriptionService

                service = TranscriptionService()
                result = service.transcribe_file("test.wav", auto_detect=True)

                assert result["detected_language"] == "ur-PK"

    def test_get_supported_languages(self, mock_env_vars: None) -> None:
        """Test getting supported languages."""
        from app.services.transcription_service import TranscriptionService

        service = TranscriptionService()
        languages = service.get_supported_languages()

        assert "en-US" in languages
        assert "ur-PK" in languages

    def test_get_language_codes(self, mock_env_vars: None) -> None:
        """Test getting language codes."""
        from app.services.transcription_service import TranscriptionService

        service = TranscriptionService()
        codes = service.get_language_codes()

        assert isinstance(codes, list)
        assert "en-US" in codes
