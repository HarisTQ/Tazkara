"""
Tests for all core modules in src/core/.
"""

from unittest.mock import MagicMock, patch

import pytest

# ==============================================================================
# AUTH CORE TESTS
# ==============================================================================


class TestAuthCorePKCE:
    """Tests for PKCE generation functions."""

    def test_generate_pkce_pair(self) -> None:
        """Test PKCE pair generation."""
        from app.core.auth import generate_pkce_pair

        verifier, challenge = generate_pkce_pair()

        # Verifier should be a string
        assert isinstance(verifier, str)
        assert len(verifier) > 30  # Should be at least 32 characters

        # Challenge should be a string
        assert isinstance(challenge, str)
        assert len(challenge) > 30  # Should be base64 encoded SHA256

        # Challenge should not equal verifier
        assert verifier != challenge

    def test_generate_pkce_pair_uniqueness(self) -> None:
        """Test that PKCE pairs are unique each time."""
        from app.core.auth import generate_pkce_pair

        pair1 = generate_pkce_pair()
        pair2 = generate_pkce_pair()

        assert pair1[0] != pair2[0]
        assert pair1[1] != pair2[1]


class TestGetGoogleOAuthUrl:
    """Tests for get_google_oauth_url function."""

    def test_get_google_oauth_url(self, mock_env_vars: None) -> None:
        """Test getting Google OAuth URL."""
        mock_client = MagicMock()

        from app.core.auth import get_google_oauth_url

        result = get_google_oauth_url(mock_client)

        assert "oauth_url" in result
        assert "code_verifier" in result
        assert "provider" in result
        assert result["provider"] == "google"

    def test_get_google_oauth_url_custom_redirect(self, mock_env_vars: None) -> None:
        """Test getting Google OAuth URL with custom redirect."""
        mock_client = MagicMock()

        from app.core.auth import get_google_oauth_url

        result = get_google_oauth_url(mock_client, "https://myapp.com/callback")

        assert "oauth_url" in result
        assert "redirect_to" in result["oauth_url"]


class TestVerifyToken:
    """Tests for verify_token function."""

    def test_verify_token_valid(self, mock_supabase_client: MagicMock) -> None:
        """Test verifying a valid token."""
        from app.core.auth import verify_token

        result = verify_token(mock_supabase_client, "valid-token")

        assert result["valid"] is True
        assert "user" in result
        assert result["user"]["id"] is not None

    def test_verify_token_invalid(self) -> None:
        """Test verifying an invalid token."""
        mock_client = MagicMock()
        mock_client.auth.get_user.side_effect = Exception("Invalid token")

        from app.core.auth import verify_token

        result = verify_token(mock_client, "invalid-token")

        assert result["valid"] is False
        assert "error" in result


class TestGetUserInfo:
    """Tests for get_user_info function."""

    def test_get_user_info_success(self, mock_supabase_client: MagicMock) -> None:
        """Test getting user info successfully."""
        # Setup profile table mock
        profile_mock = MagicMock()
        profile_mock.select.return_value = profile_mock
        profile_mock.eq.return_value = profile_mock
        profile_mock.single.return_value = profile_mock
        profile_mock.execute.return_value = MagicMock(
            data={"display_name": "Test User", "avatar_url": "https://example.com/avatar.png"}
        )
        mock_supabase_client.table.return_value = profile_mock

        from app.core.auth import get_user_info

        result = get_user_info(mock_supabase_client, "valid-token")

        assert "id" in result
        assert "email" in result
        assert "display_name" in result

    def test_get_user_info_no_user(self) -> None:
        """Test getting user info when user not found."""
        mock_client = MagicMock()
        mock_client.auth.get_user.return_value = MagicMock(user=None)

        from app.core.auth import get_user_info

        with pytest.raises(Exception, match="User not found"):
            get_user_info(mock_client, "invalid-token")


class TestSignOut:
    """Tests for sign_out function."""

    def test_sign_out_success(self, mock_supabase_client: MagicMock) -> None:
        """Test signing out successfully."""
        from app.core.auth import sign_out

        result = sign_out(mock_supabase_client, "valid-token")

        assert result["success"] is True
        assert "message" in result


class TestRefreshSession:
    """Tests for refresh_session function."""

    def test_refresh_session_success(self, mock_supabase_client: MagicMock) -> None:
        """Test refreshing session successfully."""
        from app.core.auth import refresh_session

        result = refresh_session(mock_supabase_client, "refresh-token")

        assert "access_token" in result
        assert "refresh_token" in result


# ==============================================================================
# CHAT CORE TESTS
# ==============================================================================


class TestAudioChatAssistant:
    """Tests for AudioChatAssistant class."""

    def test_init_with_api_key(self, mock_env_vars: None) -> None:
        """Test initializing with API key."""
        with patch("app.core.chat.OpenAI") as mock_openai:
            mock_openai.return_value = MagicMock()

            from app.core.chat import AudioChatAssistant

            assistant = AudioChatAssistant(api_key="test-key")

            assert assistant.api_key == "test-key"
            mock_openai.assert_called_once_with(api_key="test-key")

    def test_init_without_api_key_raises_error(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that init raises error when no API key."""
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)

        from app.core.chat import AudioChatAssistant

        with pytest.raises(ValueError, match="OpenAI API key not found"):
            AudioChatAssistant()

    def test_process_query_success(self, mock_env_vars: None) -> None:
        """Test processing a query successfully."""
        with patch("app.core.chat.OpenAI") as mock_openai:
            mock_client = MagicMock()
            mock_choice = MagicMock()
            mock_choice.message.content = "This is the AI response."
            mock_completion = MagicMock()
            mock_completion.choices = [mock_choice]
            mock_client.chat.completions.create.return_value = mock_completion
            mock_openai.return_value = mock_client

            from app.core.chat import AudioChatAssistant

            assistant = AudioChatAssistant(api_key="test-key")
            result = assistant.process_query("What happened?", "Meeting transcript here.")

            assert result == "This is the AI response."

    def test_process_query_empty_transcript_raises_error(self, mock_env_vars: None) -> None:
        """Test that processing query with empty transcript raises error."""
        with patch("app.core.chat.OpenAI") as mock_openai:
            mock_openai.return_value = MagicMock()

            from app.core.chat import AudioChatAssistant

            assistant = AudioChatAssistant(api_key="test-key")

            with pytest.raises(ValueError, match="No transcript available"):
                assistant.process_query("What happened?", "")

    def test_process_query_empty_query_raises_error(self, mock_env_vars: None) -> None:
        """Test that processing query with empty query raises error."""
        with patch("app.core.chat.OpenAI") as mock_openai:
            mock_openai.return_value = MagicMock()

            from app.core.chat import AudioChatAssistant

            assistant = AudioChatAssistant(api_key="test-key")

            with pytest.raises(ValueError, match="Query cannot be empty"):
                assistant.process_query("", "Some transcript")

    def test_reset_conversation(self, mock_env_vars: None) -> None:
        """Test resetting conversation history."""
        with patch("app.core.chat.OpenAI") as mock_openai:
            mock_openai.return_value = MagicMock()

            from app.core.chat import AudioChatAssistant

            assistant = AudioChatAssistant(api_key="test-key")
            assistant.conversation_history = [{"role": "user", "content": "test"}]

            assistant.reset_conversation()

            assert assistant.conversation_history == []

    def test_get_conversation_history(self, mock_env_vars: None) -> None:
        """Test getting conversation history."""
        with patch("app.core.chat.OpenAI") as mock_openai:
            mock_openai.return_value = MagicMock()

            from app.core.chat import AudioChatAssistant

            assistant = AudioChatAssistant(api_key="test-key")
            history = [{"role": "user", "content": "test"}]
            assistant.conversation_history = history

            result = assistant.get_conversation_history()

            assert result == history


# ==============================================================================
# HISTORY CORE TESTS
# ==============================================================================


class TestHistoryCoreFunctions:
    """Tests for history core functions."""

    def test_get_user_history(self) -> None:
        """Test getting user history."""
        mock_client = MagicMock()
        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.order.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=[{"id": "hist-1"}])
        mock_client.table.return_value = table_mock

        from app.core.history import get_user_history

        result = get_user_history(mock_client, "user-1")

        assert len(result) == 1
        assert result[0]["id"] == "hist-1"

    def test_get_history_entry(self) -> None:
        """Test getting a specific history entry."""
        mock_client = MagicMock()
        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.single.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data={"id": "hist-1", "user_id": "user-1"})
        mock_client.table.return_value = table_mock

        from app.core.history import get_history_entry

        result = get_history_entry(mock_client, "hist-1", "user-1")

        assert result is not None
        assert result["id"] == "hist-1"

    def test_create_history_entry(self) -> None:
        """Test creating a history entry."""
        mock_client = MagicMock()
        table_mock = MagicMock()
        table_mock.insert.return_value = table_mock
        table_mock.execute.return_value = MagicMock(
            data=[{"id": "new-hist", "user_id": "user-1", "recording_id": "rec-1"}]
        )
        mock_client.table.return_value = table_mock

        from app.core.history import create_history_entry

        result = create_history_entry(mock_client, "user-1", "rec-1")

        assert result["id"] == "new-hist"

    def test_create_history_entry_with_optional_fields(self) -> None:
        """Test creating history entry with optional fields."""
        mock_client = MagicMock()
        table_mock = MagicMock()
        table_mock.insert.return_value = table_mock
        table_mock.execute.return_value = MagicMock(
            data=[
                {
                    "id": "new-hist",
                    "user_id": "user-1",
                    "recording_id": "rec-1",
                    "title": "Meeting",
                }
            ]
        )
        mock_client.table.return_value = table_mock

        from app.core.history import create_history_entry

        result = create_history_entry(
            mock_client,
            "user-1",
            "rec-1",
            title="Meeting",
            summary="Summary",
        )

        assert result["title"] == "Meeting"

    def test_delete_history_entry(self) -> None:
        """Test deleting a history entry."""
        mock_client = MagicMock()
        table_mock = MagicMock()
        table_mock.delete.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.execute.return_value = MagicMock()
        mock_client.table.return_value = table_mock

        from app.core.history import delete_history_entry

        result = delete_history_entry(mock_client, "hist-1", "user-1")

        assert result is True

    def test_create_transcription(self) -> None:
        """Test creating a transcription entry."""
        mock_client = MagicMock()
        table_mock = MagicMock()
        table_mock.upsert.return_value = table_mock
        table_mock.execute.return_value = MagicMock(
            data=[
                {
                    "id": "trans-1",
                    "recording_id": "rec-1",
                    "transcript": "Test transcript",
                }
            ]
        )
        mock_client.table.return_value = table_mock

        from app.core.history import create_transcription

        result = create_transcription(
            mock_client,
            "rec-1",
            "user-1",
            "Test transcript",
            "google",
        )

        assert result["id"] == "trans-1"

    def test_get_transcription_by_recording(self) -> None:
        """Test getting transcription by recording ID."""
        mock_client = MagicMock()
        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.order.return_value = table_mock
        table_mock.limit.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=[{"id": "trans-1", "transcript": "Test"}])
        mock_client.table.return_value = table_mock

        from app.core.history import get_transcription_by_recording

        result = get_transcription_by_recording(mock_client, "rec-1")

        assert result is not None
        assert result["id"] == "trans-1"


# ==============================================================================
# TRANSCRIBE CORE TESTS
# ==============================================================================


class TestTranscribeSupportedLanguages:
    """Tests for language support functions."""

    def test_get_language_name_known(self) -> None:
        """Test getting name for known language."""
        from app.core.transcribe import get_language_name

        result = get_language_name("en-US")

        assert result == "English (United States)"

    def test_get_language_name_unknown(self) -> None:
        """Test getting name for unknown language."""
        from app.core.transcribe import get_language_name

        result = get_language_name("xx-XX")

        assert "Unknown" in result

    def test_get_all_language_codes(self) -> None:
        """Test getting all language codes."""
        from app.core.transcribe import get_all_language_codes

        codes = get_all_language_codes()

        assert isinstance(codes, list)
        assert "en-US" in codes
        assert "ur-PK" in codes
        assert "hi-IN" in codes

    def test_supported_languages_dict(self) -> None:
        """Test SUPPORTED_LANGUAGES dictionary."""
        from app.core.transcribe import SUPPORTED_LANGUAGES

        assert isinstance(SUPPORTED_LANGUAGES, dict)
        assert len(SUPPORTED_LANGUAGES) > 50  # Should have many languages


class TestDetectLanguageFromText:
    """Tests for _detect_language_from_text function."""

    def test_detect_english(self) -> None:
        """Test detecting English text."""
        from app.core.transcribe import _detect_language_from_text

        result = _detect_language_from_text("Hello, this is a test in English.")

        assert result == "en-US"

    def test_detect_urdu_script(self) -> None:
        """Test detecting Urdu script text."""
        from app.core.transcribe import _detect_language_from_text

        result = _detect_language_from_text("یہ اردو متن ہے")

        assert result == "ur-PK"

    def test_detect_short_text_returns_none(self) -> None:
        """Test that short text returns None."""
        from app.core.transcribe import _detect_language_from_text

        result = _detect_language_from_text("Hi")

        assert result is None

    def test_detect_empty_text_returns_none(self) -> None:
        """Test that empty text returns None."""
        from app.core.transcribe import _detect_language_from_text

        result = _detect_language_from_text("")

        assert result is None


class TestGetRegionLanguages:
    """Tests for _get_region_languages function."""

    def test_asia_east_region(self) -> None:
        """Test Asia East region languages."""
        from app.core.transcribe import _get_region_languages

        primary, alternatives = _get_region_languages("asia-east")

        assert primary == "ko-KR"
        assert "ja-JP" in alternatives
        assert "zh-CN" in alternatives

    def test_asia_south_region(self) -> None:
        """Test Asia South region languages."""
        from app.core.transcribe import _get_region_languages

        primary, alternatives = _get_region_languages("asia-south")

        assert primary == "hi-IN"
        assert "ur-PK" in alternatives

    def test_middle_east_region(self) -> None:
        """Test Middle East region languages."""
        from app.core.transcribe import _get_region_languages

        primary, alternatives = _get_region_languages("middle-east")

        assert primary == "ar-SA"
        assert "ur-PK" in alternatives

    def test_europe_region(self) -> None:
        """Test Europe region languages."""
        from app.core.transcribe import _get_region_languages

        primary, alternatives = _get_region_languages("europe")

        assert primary == "en-US"
        assert "es-ES" in alternatives
        assert "fr-FR" in alternatives

    def test_global_default(self) -> None:
        """Test global default languages."""
        from app.core.transcribe import _get_region_languages

        primary, alternatives = _get_region_languages(None)

        assert primary == "en-US"
        assert "ur-PK" in alternatives
        assert "ko-KR" in alternatives
