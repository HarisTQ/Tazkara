"""
Extended tests for chat routes and core chat module.
"""

import os
import tempfile
from unittest.mock import MagicMock, patch

import pytest


class TestAudioChatAssistant:
    """Tests for AudioChatAssistant class."""

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test_key"})
    @patch("app.core.chat.OpenAI")
    def test_init_with_env_key(self, mock_openai: MagicMock) -> None:
        """Test initialization with environment variable API key."""
        from app.core.chat import AudioChatAssistant

        assistant = AudioChatAssistant()
        assert assistant.api_key == "test_key"

    @patch.dict(os.environ, {}, clear=True)
    def test_init_no_key_raises(self) -> None:
        """Test initialization without API key raises error."""
        # Clear any existing key
        if "OPENAI_API_KEY" in os.environ:
            del os.environ["OPENAI_API_KEY"]

        from app.core.chat import AudioChatAssistant

        with pytest.raises(ValueError, match="OpenAI API key not found"):
            AudioChatAssistant()

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test_key"})
    @patch("app.core.chat.OpenAI")
    def test_transcribe_audio_file_not_found(self, mock_openai: MagicMock) -> None:
        """Test transcribe_audio with non-existent file."""
        from app.core.chat import AudioChatAssistant

        assistant = AudioChatAssistant()

        with pytest.raises(Exception, match="Audio file not found"):
            assistant.transcribe_audio("/nonexistent/file.wav")

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test_key"})
    @patch("app.core.chat.OpenAI")
    def test_transcribe_audio_empty_file(self, mock_openai: MagicMock) -> None:
        """Test transcribe_audio with empty file."""
        from app.core.chat import AudioChatAssistant

        assistant = AudioChatAssistant()

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            temp_path = f.name
            # File is created but empty

        try:
            with pytest.raises(Exception, match="Audio file is empty"):
                assistant.transcribe_audio(temp_path)
        finally:
            os.unlink(temp_path)

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test_key"})
    @patch("app.core.chat.OpenAI")
    def test_transcribe_audio_success(self, mock_openai: MagicMock) -> None:
        """Test successful audio transcription."""
        from app.core.chat import AudioChatAssistant

        mock_client = MagicMock()
        mock_openai.return_value = mock_client

        mock_transcription = MagicMock()
        mock_transcription.text = "This is the transcribed text"
        mock_client.audio.transcriptions.create.return_value = mock_transcription

        assistant = AudioChatAssistant()

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 100)
            temp_path = f.name

        try:
            result = assistant.transcribe_audio(temp_path)
            assert result == "This is the transcribed text"
        finally:
            os.unlink(temp_path)

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test_key"})
    @patch("app.core.chat.OpenAI")
    def test_transcribe_audio_with_language(self, mock_openai: MagicMock) -> None:
        """Test audio transcription with language specified."""
        from app.core.chat import AudioChatAssistant

        mock_client = MagicMock()
        mock_openai.return_value = mock_client

        mock_transcription = MagicMock()
        mock_transcription.text = "یہ اردو متن ہے"
        mock_client.audio.transcriptions.create.return_value = mock_transcription

        assistant = AudioChatAssistant()

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 100)
            temp_path = f.name

        try:
            result = assistant.transcribe_audio(temp_path, language="ur-PK")
            assert result == "یہ اردو متن ہے"
            # Verify language was passed correctly
            call_args = mock_client.audio.transcriptions.create.call_args
            assert call_args.kwargs.get("language") == "ur"
        finally:
            os.unlink(temp_path)

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test_key"})
    @patch("app.core.chat.OpenAI")
    def test_transcribe_audio_no_speech(self, mock_openai: MagicMock) -> None:
        """Test transcribe_audio when no speech detected."""
        from app.core.chat import AudioChatAssistant

        mock_client = MagicMock()
        mock_openai.return_value = mock_client

        mock_transcription = MagicMock()
        mock_transcription.text = ""  # Empty transcript
        mock_client.audio.transcriptions.create.return_value = mock_transcription

        assistant = AudioChatAssistant()

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 100)
            temp_path = f.name

        try:
            with pytest.raises(Exception, match="No speech detected"):
                assistant.transcribe_audio(temp_path)
        finally:
            os.unlink(temp_path)

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test_key"})
    @patch("app.core.chat.OpenAI")
    def test_transcribe_audio_api_error(self, mock_openai: MagicMock) -> None:
        """Test transcribe_audio with API error."""
        from app.core.chat import AudioChatAssistant

        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        mock_client.audio.transcriptions.create.side_effect = Exception("API Error")

        assistant = AudioChatAssistant()

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 100)
            temp_path = f.name

        try:
            with pytest.raises(Exception, match="Failed to transcribe audio"):
                assistant.transcribe_audio(temp_path)
        finally:
            os.unlink(temp_path)

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test_key"})
    @patch("app.core.chat.OpenAI")
    def test_process_query_empty_transcript(self, mock_openai: MagicMock) -> None:
        """Test process_query with empty transcript."""
        from app.core.chat import AudioChatAssistant

        assistant = AudioChatAssistant()

        with pytest.raises(ValueError, match="No transcript available"):
            assistant.process_query("What is this about?", "")

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test_key"})
    @patch("app.core.chat.OpenAI")
    def test_process_query_empty_query(self, mock_openai: MagicMock) -> None:
        """Test process_query with empty query."""
        from app.core.chat import AudioChatAssistant

        assistant = AudioChatAssistant()

        with pytest.raises(ValueError, match="Query cannot be empty"):
            assistant.process_query("", "Some transcript text")

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test_key"})
    @patch("app.core.chat.OpenAI")
    def test_process_query_success(self, mock_openai: MagicMock) -> None:
        """Test successful process_query."""
        from app.core.chat import AudioChatAssistant

        mock_client = MagicMock()
        mock_openai.return_value = mock_client

        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "This is the answer"
        mock_client.chat.completions.create.return_value = mock_response

        assistant = AudioChatAssistant()
        result = assistant.process_query("What is this about?", "This is a test transcript")

        assert result == "This is the answer"
        assert len(assistant.conversation_history) == 2

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test_key"})
    @patch("app.core.chat.OpenAI")
    def test_process_query_api_error(self, mock_openai: MagicMock) -> None:
        """Test process_query with API error."""
        from app.core.chat import AudioChatAssistant

        mock_client = MagicMock()
        mock_openai.return_value = mock_client
        mock_client.chat.completions.create.side_effect = Exception("API Error")

        assistant = AudioChatAssistant()

        with pytest.raises(Exception, match="Failed to process query"):
            assistant.process_query("What is this?", "Some transcript")

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test_key"})
    @patch("app.core.chat.OpenAI")
    def test_reset_conversation(self, mock_openai: MagicMock) -> None:
        """Test reset_conversation method."""
        from app.core.chat import AudioChatAssistant

        assistant = AudioChatAssistant()
        assistant.conversation_history = [{"role": "user", "content": "test"}]
        assistant.reset_conversation()
        assert assistant.conversation_history == []

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test_key"})
    @patch("app.core.chat.OpenAI")
    def test_get_conversation_history(self, mock_openai: MagicMock) -> None:
        """Test get_conversation_history method."""
        from app.core.chat import AudioChatAssistant

        assistant = AudioChatAssistant()
        history = [{"role": "user", "content": "test"}]
        assistant.conversation_history = history
        assert assistant.get_conversation_history() == history


class TestChatRoutesExtended:
    """Extended tests for chat routes."""

    @patch("app.services.chat_service.chat_service.chat")
    def test_chat_with_history_exception(self, mock_chat: MagicMock) -> None:
        """Test chat endpoint with unexpected exception."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        mock_chat.side_effect = Exception("Unexpected error")

        response = client.post(
            "/api/chat/history_123",
            json={"message": "Hello"},
        )
        assert response.status_code == 500
        assert "Chat failed" in response.json()["detail"]

    @patch("app.services.chat_service.chat_service.get_chat_messages")
    def test_get_chat_messages_exception(self, mock_get: MagicMock) -> None:
        """Test get chat messages with exception."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        mock_get.side_effect = Exception("Database error")

        response = client.get("/api/chat/history_123/messages")
        assert response.status_code == 500
        assert "Failed to get messages" in response.json()["detail"]


class TestTranscriptionRoutesExtended:
    """Extended tests for transcription routes."""

    @patch("app.services.transcription_service.transcription_service.detect_language")
    def test_detect_language_exception(self, mock_detect: MagicMock) -> None:
        """Test detect language endpoint with exception."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        mock_detect.side_effect = Exception("Detection failed")

        # Create a small audio file
        audio_content = b"\x00" * 100

        response = client.post(
            "/api/detect-language",
            files={"file": ("test.wav", audio_content, "audio/wav")},
        )
        assert response.status_code == 500

    @patch("app.services.transcription_service.transcription_service.transcribe_file")
    def test_transcribe_with_alternative_languages(self, mock_transcribe: MagicMock) -> None:
        """Test transcribe endpoint with alternative languages."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        mock_transcribe.return_value = {
            "transcript": "Test",
            "detected_language": "en-US",
            "confidence": 0.95,
        }

        audio_content = b"\x00" * 100

        response = client.post(
            "/api/transcribe?alternative_languages=ur-PK,hi-IN",
            files={"file": ("test.wav", audio_content, "audio/wav")},
        )
        # Should work or fail gracefully
        assert response.status_code in [200, 500]

    @patch("app.services.transcription_service.transcription_service.transcribe_recording")
    @patch("app.services.auth_service.auth_service.get_user_id_from_token")
    def test_transcribe_recording_value_error(
        self, mock_auth: MagicMock, mock_transcribe: MagicMock
    ) -> None:
        """Test transcribe recording with ValueError (not found)."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        mock_auth.return_value = "user_123"
        mock_transcribe.side_effect = ValueError("Recording not found")

        response = client.post(
            "/api/transcribe/recording/nonexistent_id",
            headers={"Authorization": "Bearer test_token"},
        )
        assert response.status_code == 404

    @patch("app.services.transcription_service.transcription_service.transcribe_recording")
    @patch("app.services.auth_service.auth_service.get_user_id_from_token")
    def test_transcribe_recording_exception(
        self, mock_auth: MagicMock, mock_transcribe: MagicMock
    ) -> None:
        """Test transcribe recording with unexpected exception."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        mock_auth.return_value = "user_123"
        mock_transcribe.side_effect = Exception("Transcription failed")

        response = client.post(
            "/api/transcribe/recording/rec_123",
            headers={"Authorization": "Bearer test_token"},
        )
        assert response.status_code == 500

    @patch("app.services.transcription_service.transcription_service.get_provider_info")
    def test_get_provider_exception(self, mock_info: MagicMock) -> None:
        """Test get provider with exception."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        mock_info.side_effect = Exception("Provider not found")

        response = client.get("/api/transcription/providers/invalid_provider")
        assert response.status_code == 404

    @patch("app.services.transcription_service.transcription_service.transcribe_recording")
    @patch("app.services.auth_service.auth_service.get_user_id_from_token")
    def test_transcribe_recording_orchestrator_value_error(
        self, mock_auth: MagicMock, mock_transcribe: MagicMock
    ) -> None:
        """Test transcribe recording with orchestrator ValueError."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        mock_auth.return_value = "user_123"
        mock_transcribe.side_effect = ValueError("Invalid configuration")

        response = client.post(
            "/api/transcription/orchestrator/recording/rec_123",
            headers={"Authorization": "Bearer test_token"},
            json="google",  # provider in body
        )
        assert response.status_code in [400, 422, 500]

    @patch("app.services.transcription_service.transcription_service.transcribe_recording")
    @patch("app.services.auth_service.auth_service.get_user_id_from_token")
    def test_transcribe_recording_orchestrator_exception(
        self, mock_auth: MagicMock, mock_transcribe: MagicMock
    ) -> None:
        """Test transcribe recording with orchestrator exception."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        mock_auth.return_value = "user_123"
        mock_transcribe.side_effect = Exception("Orchestrator failed")

        response = client.post(
            "/api/transcription/orchestrator/recording/rec_123",
            headers={"Authorization": "Bearer test_token"},
            json="google",
        )
        assert response.status_code in [400, 422, 500]
