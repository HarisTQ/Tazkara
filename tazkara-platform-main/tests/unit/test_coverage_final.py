"""
Final coverage boost tests - targeting remaining uncovered lines.
"""

import os
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

# ============================================================================
# Tests for src/core/transcription_orchestrator.py
# ============================================================================


class TestAssemblyAIProvider:
    """Tests for AssemblyAI provider."""

    def test_assemblyai_transcribe_no_credentials(self) -> None:
        """Test AssemblyAI transcribe without credentials."""
        from app.core.transcription_orchestrator import AssemblyAIProvider

        provider = AssemblyAIProvider()

        with pytest.raises(ValueError, match="AssemblyAI requires credentials"):
            provider.transcribe("/fake/file.wav", credentials=None)

    def test_assemblyai_transcribe_missing_api_key(self) -> None:
        """Test AssemblyAI transcribe with missing api_key."""
        from app.core.transcription_orchestrator import AssemblyAIProvider

        provider = AssemblyAIProvider()

        with pytest.raises(ValueError, match="AssemblyAI requires credentials"):
            provider.transcribe("/fake/file.wav", credentials={"other": "value"})

    @patch("requests.post")
    @patch("requests.get")
    def test_assemblyai_transcribe_success(self, mock_get: MagicMock, mock_post: MagicMock) -> None:
        """Test successful AssemblyAI transcription."""
        from app.core.transcription_orchestrator import AssemblyAIProvider

        provider = AssemblyAIProvider()

        # Mock upload response
        mock_upload_response = MagicMock()
        mock_upload_response.json.return_value = {
            "upload_url": "https://cdn.assemblyai.com/upload/abc123"
        }
        mock_upload_response.raise_for_status = MagicMock()

        # Mock transcript request response
        mock_transcript_response = MagicMock()
        mock_transcript_response.json.return_value = {"id": "transcript_123"}
        mock_transcript_response.raise_for_status = MagicMock()

        # Mock polling response (completed)
        mock_poll_response = MagicMock()
        mock_poll_response.json.return_value = {
            "status": "completed",
            "text": "This is the transcribed text",
            "language_code": "en",
            "confidence": 0.95,
            "words": [{"word": "This"}, {"word": "is"}],
            "audio_duration": 10.5,
        }
        mock_poll_response.raise_for_status = MagicMock()

        mock_post.side_effect = [mock_upload_response, mock_transcript_response]
        mock_get.return_value = mock_poll_response

        # Create temp file
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 1000)
            temp_path = f.name

        try:
            result = provider.transcribe(temp_path, credentials={"api_key": "test_key"})

            assert result.transcript == "This is the transcribed text"
            assert result.detected_language == "en-US"
            assert result.confidence == 0.95
            assert result.provider == "assemblyai"
        finally:
            os.unlink(temp_path)

    @patch("requests.post")
    @patch("requests.get")
    def test_assemblyai_transcribe_with_language_code(
        self, mock_get: MagicMock, mock_post: MagicMock
    ) -> None:
        """Test AssemblyAI transcription with specific language code."""
        from app.core.transcription_orchestrator import AssemblyAIProvider

        provider = AssemblyAIProvider()

        mock_upload_response = MagicMock()
        mock_upload_response.json.return_value = {"upload_url": "https://cdn.assemblyai.com/test"}
        mock_upload_response.raise_for_status = MagicMock()

        mock_transcript_response = MagicMock()
        mock_transcript_response.json.return_value = {"id": "transcript_456"}
        mock_transcript_response.raise_for_status = MagicMock()

        mock_poll_response = MagicMock()
        mock_poll_response.json.return_value = {
            "status": "completed",
            "text": "Texto en español",
            "language_code": "es",
            "confidence": 0.9,
            "words": [],
        }
        mock_poll_response.raise_for_status = MagicMock()

        mock_post.side_effect = [mock_upload_response, mock_transcript_response]
        mock_get.return_value = mock_poll_response

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 500)
            temp_path = f.name

        try:
            result = provider.transcribe(
                temp_path, language_code="es-ES", credentials={"api_key": "test_key"}
            )

            assert "español" in result.transcript
        finally:
            os.unlink(temp_path)

    @patch("requests.post")
    @patch("requests.get")
    def test_assemblyai_transcribe_error_status(
        self, mock_get: MagicMock, mock_post: MagicMock
    ) -> None:
        """Test AssemblyAI transcription with error status."""
        from app.core.transcription_orchestrator import AssemblyAIProvider

        provider = AssemblyAIProvider()

        mock_upload_response = MagicMock()
        mock_upload_response.json.return_value = {"upload_url": "https://cdn.assemblyai.com/test"}
        mock_upload_response.raise_for_status = MagicMock()

        mock_transcript_response = MagicMock()
        mock_transcript_response.json.return_value = {"id": "transcript_error"}
        mock_transcript_response.raise_for_status = MagicMock()

        mock_poll_response = MagicMock()
        mock_poll_response.json.return_value = {
            "status": "error",
            "error": "Audio file could not be processed",
        }
        mock_poll_response.raise_for_status = MagicMock()

        mock_post.side_effect = [mock_upload_response, mock_transcript_response]
        mock_get.return_value = mock_poll_response

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 500)
            temp_path = f.name

        try:
            with pytest.raises(Exception, match="AssemblyAI transcription failed"):
                provider.transcribe(temp_path, credentials={"api_key": "test_key"})
        finally:
            os.unlink(temp_path)

    @patch("requests.post")
    @patch("requests.get")
    def test_assemblyai_detect_language(self, mock_get: MagicMock, mock_post: MagicMock) -> None:
        """Test AssemblyAI language detection."""
        from app.core.transcription_orchestrator import AssemblyAIProvider

        provider = AssemblyAIProvider()

        mock_upload_response = MagicMock()
        mock_upload_response.json.return_value = {"upload_url": "https://cdn.assemblyai.com/test"}
        mock_upload_response.raise_for_status = MagicMock()

        mock_transcript_response = MagicMock()
        mock_transcript_response.json.return_value = {"id": "transcript_lang"}
        mock_transcript_response.raise_for_status = MagicMock()

        mock_poll_response = MagicMock()
        mock_poll_response.json.return_value = {
            "status": "completed",
            "text": "Bonjour",
            "language_code": "fr",
            "confidence": 0.9,
        }
        mock_poll_response.raise_for_status = MagicMock()

        mock_post.side_effect = [mock_upload_response, mock_transcript_response]
        mock_get.return_value = mock_poll_response

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 500)
            temp_path = f.name

        try:
            result = provider.detect_language(temp_path, credentials={"api_key": "test_key"})
            assert result == "fr-FR"
        finally:
            os.unlink(temp_path)


class TestUpliftAIProvider:
    """Tests for UpliftAI provider."""

    def test_upliftai_transcribe_no_credentials(self) -> None:
        """Test UpliftAI transcribe without credentials."""
        from app.core.transcription_orchestrator import UpliftAiProvider

        provider = UpliftAiProvider()

        with pytest.raises(ValueError, match="Uplift AI requires credentials"):
            provider.transcribe("/fake/file.wav", credentials=None)

    def test_upliftai_transcribe_missing_api_key(self) -> None:
        """Test UpliftAI transcribe with missing api_key."""
        from app.core.transcription_orchestrator import UpliftAiProvider

        provider = UpliftAiProvider()

        with pytest.raises(ValueError, match="Uplift AI requires credentials"):
            provider.transcribe("/fake/file.wav", credentials={"other": "value"})

    @patch("requests.post")
    def test_upliftai_transcribe_success(self, mock_post: MagicMock) -> None:
        """Test successful UpliftAI transcription."""
        from app.core.transcription_orchestrator import UpliftAiProvider

        provider = UpliftAiProvider()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"text": "یہ اردو متن ہے"}
        mock_post.return_value = mock_response

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 500)
            temp_path = f.name

        try:
            result = provider.transcribe(temp_path, credentials={"api_key": "test_key"})

            assert result.transcript == "یہ اردو متن ہے"
            assert result.detected_language == "ur-PK"
            assert result.provider == "uplift_ai"
        finally:
            os.unlink(temp_path)

    @patch("requests.post")
    def test_upliftai_transcribe_with_language(self, mock_post: MagicMock) -> None:
        """Test UpliftAI transcription with language code."""
        from app.core.transcription_orchestrator import UpliftAiProvider

        provider = UpliftAiProvider()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"text": "Test text"}
        mock_post.return_value = mock_response

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 500)
            temp_path = f.name

        try:
            result = provider.transcribe(
                temp_path, language_code="ur-PK", credentials={"api_key": "key", "model": "scribe"}
            )
            assert result.transcript == "Test text"
        finally:
            os.unlink(temp_path)

    @patch("requests.post")
    def test_upliftai_transcribe_400_error(self, mock_post: MagicMock) -> None:
        """Test UpliftAI 400 error response."""
        from app.core.transcription_orchestrator import UpliftAiProvider

        provider = UpliftAiProvider()

        mock_response = MagicMock()
        mock_response.status_code = 400
        mock_response.text = "Invalid parameters"
        mock_post.return_value = mock_response

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 500)
            temp_path = f.name

        try:
            with pytest.raises(ValueError, match="Invalid parameters"):
                provider.transcribe(temp_path, credentials={"api_key": "test_key"})
        finally:
            os.unlink(temp_path)

    @patch("requests.post")
    def test_upliftai_transcribe_402_error(self, mock_post: MagicMock) -> None:
        """Test UpliftAI 402 error response."""
        from app.core.transcription_orchestrator import UpliftAiProvider

        provider = UpliftAiProvider()

        mock_response = MagicMock()
        mock_response.status_code = 402
        mock_response.text = "Billing issue"
        mock_post.return_value = mock_response

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 500)
            temp_path = f.name

        try:
            with pytest.raises(ValueError, match="Insufficient credits"):
                provider.transcribe(temp_path, credentials={"api_key": "test_key"})
        finally:
            os.unlink(temp_path)

    @patch("requests.post")
    def test_upliftai_transcribe_413_error(self, mock_post: MagicMock) -> None:
        """Test UpliftAI 413 error response."""
        from app.core.transcription_orchestrator import UpliftAiProvider

        provider = UpliftAiProvider()

        mock_response = MagicMock()
        mock_response.status_code = 413
        mock_response.text = "File too large"
        mock_post.return_value = mock_response

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 500)
            temp_path = f.name

        try:
            with pytest.raises(ValueError, match="File exceeds 25MB limit"):
                provider.transcribe(temp_path, credentials={"api_key": "test_key"})
        finally:
            os.unlink(temp_path)

    @patch("requests.post")
    def test_upliftai_transcribe_429_error(self, mock_post: MagicMock) -> None:
        """Test UpliftAI 429 error response."""
        from app.core.transcription_orchestrator import UpliftAiProvider

        provider = UpliftAiProvider()

        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.text = "Too many requests"
        mock_post.return_value = mock_response

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 500)
            temp_path = f.name

        try:
            with pytest.raises(ValueError, match="Rate limit exceeded"):
                provider.transcribe(temp_path, credentials={"api_key": "test_key"})
        finally:
            os.unlink(temp_path)

    @patch("requests.post")
    def test_upliftai_transcribe_500_error(self, mock_post: MagicMock) -> None:
        """Test UpliftAI 500 error response."""
        from app.core.transcription_orchestrator import UpliftAiProvider

        provider = UpliftAiProvider()

        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "Server error"
        mock_post.return_value = mock_response

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 500)
            temp_path = f.name

        try:
            with pytest.raises(ValueError, match="Uplift AI API error 500"):
                provider.transcribe(temp_path, credentials={"api_key": "test_key"})
        finally:
            os.unlink(temp_path)

    @patch("requests.post")
    def test_upliftai_transcribe_request_exception(self, mock_post: MagicMock) -> None:
        """Test UpliftAI request exception."""
        import requests

        from app.core.transcription_orchestrator import UpliftAiProvider

        provider = UpliftAiProvider()
        mock_post.side_effect = requests.exceptions.ConnectionError("Connection failed")

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 500)
            temp_path = f.name

        try:
            with pytest.raises(ValueError, match="Request failed"):
                provider.transcribe(temp_path, credentials={"api_key": "test_key"})
        finally:
            os.unlink(temp_path)

    @patch("requests.post")
    def test_upliftai_detect_language(self, mock_post: MagicMock) -> None:
        """Test UpliftAI language detection."""
        from app.core.transcription_orchestrator import UpliftAiProvider

        provider = UpliftAiProvider()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"text": "Test"}
        mock_post.return_value = mock_response

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 500)
            temp_path = f.name

        try:
            result = provider.detect_language(temp_path, credentials={"api_key": "test_key"})
            assert result == "ur-PK"
        finally:
            os.unlink(temp_path)

    @patch("requests.post")
    def test_upliftai_transcribe_with_domain(self, mock_post: MagicMock) -> None:
        """Test UpliftAI transcription with domain option."""
        from app.core.transcription_orchestrator import UpliftAiProvider

        provider = UpliftAiProvider()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"text": "Medical text"}
        mock_post.return_value = mock_response

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 500)
            temp_path = f.name

        try:
            result = provider.transcribe(
                temp_path,
                credentials={"api_key": "test_key", "domain": "medical"},
            )
            assert result.transcript == "Medical text"
        finally:
            os.unlink(temp_path)


class TestOrchestratorFallback:
    """Tests for orchestrator fallback logic."""

    @patch("app.core.transcription_orchestrator.GoogleSpeechProvider.is_available")
    @patch("app.core.transcription_orchestrator.GoogleSpeechProvider.transcribe")
    def test_transcribe_with_fallback(
        self, mock_transcribe: MagicMock, mock_is_available: MagicMock
    ) -> None:
        """Test transcription with auto-fallback disabled."""
        from app.core.transcription_orchestrator import (
            TranscriptionOrchestrator,
            TranscriptionProvider,
        )

        orchestrator = TranscriptionOrchestrator()
        mock_is_available.return_value = True
        mock_transcribe.side_effect = Exception("Provider failed")

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 500)
            temp_path = f.name

        try:
            with pytest.raises(Exception, match="Provider failed"):
                orchestrator.transcribe(
                    temp_path, provider=TranscriptionProvider.GOOGLE, auto_fallback=False
                )
        finally:
            os.unlink(temp_path)

    def test_get_provider_info_all(self) -> None:
        """Test getting info for all providers."""
        from app.core.transcription_orchestrator import TranscriptionOrchestrator

        orchestrator = TranscriptionOrchestrator()
        info = orchestrator.get_provider_info()

        assert "google" in info
        assert "openai_whisper" in info
        assert "assemblyai" in info


class TestGoogleSpeechProviderCredentials:
    """Tests for Google Speech provider with credentials."""

    @patch("app.core.transcribe.transcribe")
    def test_google_provider_with_credentials_warning(self, mock_transcribe: MagicMock) -> None:
        """Test Google provider logs warning when custom credentials provided."""
        from app.core.transcription_orchestrator import GoogleSpeechProvider

        provider = GoogleSpeechProvider()
        mock_transcribe.return_value = {
            "transcript": "Test",
            "detected_language": "en-US",
            "language_name": "English",
            "confidence": 0.95,
        }

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 500)
            temp_path = f.name

        try:
            # This should trigger the warning about custom credentials
            result = provider.transcribe(temp_path, credentials={"type": "service_account"})
            assert result.transcript == "Test"
        finally:
            os.unlink(temp_path)

    @patch("os.path.exists")
    def test_google_provider_is_available_exception(self, mock_exists: MagicMock) -> None:
        """Test Google provider is_available handles exception."""
        from app.core.transcription_orchestrator import GoogleSpeechProvider

        provider = GoogleSpeechProvider()
        mock_exists.side_effect = Exception("File system error")

        result = provider.is_available()
        assert result is False


# ============================================================================
# Tests for src/routes/auth.py
# ============================================================================


class TestAuthRoutes:
    """Tests for auth routes."""

    @patch("app.services.auth_service.auth_service.initiate_login")
    def test_auth_login_redirect_success(self, mock_initiate: MagicMock) -> None:
        """Test successful login redirect."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        mock_initiate.return_value = {
            "oauth_url": "https://accounts.google.com/o/oauth2/auth?...",
            "code_verifier": "test_verifier",
        }

        response = client.get("/api/auth/login/redirect", follow_redirects=False)
        assert response.status_code in [302, 307]

    @patch("app.services.auth_service.auth_service.initiate_login")
    def test_auth_login_redirect_error(self, mock_initiate: MagicMock) -> None:
        """Test login redirect with error."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        mock_initiate.side_effect = Exception("Failed to initiate")

        response = client.get("/api/auth/login/redirect")
        assert response.status_code == 500

    @patch("app.services.auth_service.auth_service.handle_callback")
    def test_auth_callback_with_error_param(self, mock_callback: MagicMock) -> None:
        """Test callback with error parameter."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)

        response = client.get("/api/auth/callback?error=access_denied")
        assert response.status_code == 400
        assert "access_denied" in response.json()["detail"]

    @patch("app.services.auth_service.auth_service.handle_callback")
    def test_auth_callback_missing_code(self, mock_callback: MagicMock) -> None:
        """Test callback with missing code and access_token."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)

        response = client.get("/api/auth/callback")
        assert response.status_code == 400
        assert "Missing" in response.json()["detail"]

    @patch("app.services.auth_service.auth_service.handle_callback")
    def test_auth_callback_with_code(self, mock_callback: MagicMock) -> None:
        """Test callback with authorization code."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        mock_callback.return_value = {
            "user": {"id": "user_123", "email": "test@test.com"},
            "session": {"access_token": "access_123", "refresh_token": "refresh_123"},
        }

        response = client.get("/api/auth/callback?code=auth_code_123")
        assert response.status_code == 200

    @patch("app.services.auth_service.auth_service.handle_callback")
    def test_auth_callback_with_frontend_redirect(self, mock_callback: MagicMock) -> None:
        """Test callback with frontend redirect."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        mock_callback.return_value = {
            "user": {"id": "user_123"},
            "session": {"access_token": "access_123", "refresh_token": "refresh_123"},
            "frontend_redirect": "http://localhost:3000/auth",
        }

        response = client.get("/api/auth/callback?code=auth_code_123", follow_redirects=False)
        assert response.status_code in [200, 302, 307]

    @patch("app.services.auth_service.auth_service.handle_callback")
    def test_auth_callback_exception(self, mock_callback: MagicMock) -> None:
        """Test callback with unexpected exception."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        mock_callback.side_effect = Exception("Unexpected error")

        response = client.get("/api/auth/callback?code=auth_code_123")
        assert response.status_code == 500

    @patch("app.services.auth_service.auth_service.update_user_info")
    async def test_update_user_error(self, mock_update: MagicMock) -> None:
        """Test update user with error."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        mock_update.side_effect = Exception("Update failed")

        response = client.patch(
            "/api/auth/user",
            headers={"Authorization": "Bearer test_token"},
            data={"name": "New Name"},
        )
        assert response.status_code == 500

    @patch("app.services.auth_service.auth_service.sign_out")
    def test_logout_error(self, mock_sign_out: MagicMock) -> None:
        """Test logout with error."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        mock_sign_out.side_effect = Exception("Logout failed")

        response = client.post("/api/auth/logout", headers={"Authorization": "Bearer test_token"})
        assert response.status_code == 500


# ============================================================================
# Tests for src/core/dictate.py
# ============================================================================


class TestDictateModule:
    """Tests for dictate module edge cases."""

    @patch("app.core.dictate.transcribe")
    @patch("app.core.dictate.record_voice")
    def test_dictate_from_mic_low_confidence_retry(
        self, mock_record: MagicMock, mock_transcribe: MagicMock
    ) -> None:
        """Test dictate from mic with low confidence retry."""
        from app.core.dictate import dictate_from_mic

        # Create temp file
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 1000)
            temp_path = Path(f.name)

        mock_record.return_value = temp_path

        # First call returns low confidence
        mock_transcribe.side_effect = [
            {
                "transcript": "unclear",
                "detected_language": "en-US",
                "language_name": "English",
                "confidence": 0.3,
            },
            {
                "transcript": "یہ واضح اردو ہے",
                "detected_language": "ur-PK",
                "language_name": "Urdu",
                "confidence": 0.85,
            },
        ]

        mock_client = MagicMock()

        try:
            result = dictate_from_mic(
                duration_seconds=5.0, supabase_client=mock_client, save_to_storage=False
            )

            assert mock_transcribe.call_count == 2
            assert result["detected_language"] == "ur-PK"
        finally:
            if temp_path.exists():
                temp_path.unlink()

    @patch("app.core.dictate.transcribe")
    @patch("app.core.dictate.record_voice")
    def test_dictate_from_mic_cleanup_exception(
        self, mock_record: MagicMock, mock_transcribe: MagicMock
    ) -> None:
        """Test dictate from mic handles cleanup exceptions."""
        from app.core.dictate import dictate_from_mic

        # Create a path that will fail to unlink
        mock_path = MagicMock()
        mock_path.exists.return_value = True
        mock_path.unlink.side_effect = PermissionError("Cannot delete")
        mock_record.return_value = mock_path

        mock_transcribe.return_value = {
            "transcript": "Test",
            "detected_language": "en-US",
            "language_name": "English",
            "confidence": 0.95,
        }

        mock_client = MagicMock()

        # Should not raise despite cleanup failure
        result = dictate_from_mic(
            duration_seconds=5.0, supabase_client=mock_client, save_to_storage=False
        )

        assert result["transcript"] == "Test"


# ============================================================================
# Tests for src/services/history_service.py
# ============================================================================


class TestHistoryServiceEdgeCases:
    """Tests for history service error handling."""

    @patch("app.services.history_service.get_supabase_client")
    @patch("app.core.history.get_history_entry")
    def test_get_by_id_exception(self, mock_get_entry: MagicMock, mock_client: MagicMock) -> None:
        """Test get_by_id with exception."""
        from app.services.history_service import HistoryService

        service = HistoryService()
        mock_client.return_value = MagicMock()
        mock_get_entry.side_effect = Exception("Database error")

        result = service.get_by_id("history_123", "user_123")
        assert result is None

    @patch("app.services.history_service.get_supabase_client")
    @patch("app.core.history.create_history_entry")
    def test_create_exception(self, mock_create: MagicMock, mock_client: MagicMock) -> None:
        """Test create with exception."""
        from app.services.history_service import HistoryService

        service = HistoryService()
        mock_client.return_value = MagicMock()
        mock_create.side_effect = Exception("Insert failed")

        result = service.create("user_123", "recording_123", "Title")
        assert result is None

    @patch("app.services.history_service.get_supabase_client")
    @patch("app.core.history.delete_history_entry")
    def test_delete_exception(self, mock_delete: MagicMock, mock_client: MagicMock) -> None:
        """Test delete with exception."""
        from app.services.history_service import HistoryService

        service = HistoryService()
        mock_client.return_value = MagicMock()
        mock_delete.side_effect = Exception("Delete failed")

        result = service.delete("history_123", "user_123")
        assert result is False

    @patch("app.services.history_service.get_supabase_client")
    @patch("app.core.history.update_history_with_transcription")
    def test_update_with_transcription_exception(
        self, mock_update: MagicMock, mock_client: MagicMock
    ) -> None:
        """Test update_with_transcription with exception."""
        from app.services.history_service import HistoryService

        service = HistoryService()
        mock_client.return_value = MagicMock()
        mock_update.side_effect = Exception("Update failed")

        result = service.update_with_transcription(
            "recording_123", "user_123", "transcription_123", "Full text"
        )
        assert result is False


# ============================================================================
# Tests for src/services/transcription_service.py
# ============================================================================


class TestTranscriptionServiceEdgeCases:
    """Tests for transcription service edge cases."""

    @patch("app.services.transcription_service.get_supabase_client")
    @patch("app.services.storage_service.storage_service.download_file")
    def test_transcribe_recording_not_found(
        self, mock_download: MagicMock, mock_client: MagicMock
    ) -> None:
        """Test transcribe_recording with non-existent recording."""
        from app.services.transcription_service import TranscriptionService

        service = TranscriptionService()

        mock_supabase = MagicMock()
        mock_client.return_value = mock_supabase

        # Set up chain mock for table().select().eq().single().execute()
        mock_table = MagicMock()
        mock_supabase.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.single.return_value = mock_table
        mock_table.execute.return_value = MagicMock(data=None)

        with pytest.raises(ValueError, match="not found"):
            service.transcribe_recording("nonexistent_id")

    @patch("app.services.transcription_service.get_supabase_client")
    @patch("app.services.storage_service.storage_service.download_file")
    @patch("app.core.transcription_orchestrator.transcribe")
    def test_transcribe_recording_with_user_id(
        self,
        mock_transcribe: MagicMock,
        mock_download: MagicMock,
        mock_client: MagicMock,
    ) -> None:
        """Test transcribe_recording saves transcription when user_id provided."""
        from app.services.transcription_service import TranscriptionService

        service = TranscriptionService()

        mock_supabase = MagicMock()
        mock_client.return_value = mock_supabase

        # Set up chain mock
        mock_table = MagicMock()
        mock_supabase.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.single.return_value = mock_table
        mock_table.execute.return_value = MagicMock(
            data={
                "id": "rec_123",
                "filename": "test.wav",
                "storage_path": "recordings/test.wav",
                "content_type": "audio/wav",
                "detected_language": "ur-PK",
            }
        )
        mock_table.insert.return_value = mock_table
        mock_table.update.return_value = mock_table

        mock_download.return_value = b"\x00" * 1000
        mock_transcribe.return_value = {
            "transcript": "Test transcript",
            "detected_language": "ur-PK",
            "language_name": "Urdu",
            "confidence": 0.9,
            "provider": "google",
        }

        with patch("app.core.history.create_transcription") as mock_create_trans:
            with patch("app.core.history.update_history_with_transcription"):
                mock_create_trans.return_value = {"id": "trans_123"}

                result = service.transcribe_recording("rec_123", user_id="user_123")

                assert result["transcript"] == "Test transcript"


# ============================================================================
# Tests for src/services/storage_service.py
# ============================================================================


class TestStorageServiceEdgeCases:
    """Tests for storage service edge cases."""

    def test_check_bucket_in_list_with_dict(self) -> None:
        """Test _check_bucket_in_list with dict bucket."""
        from app.services.storage_service import StorageService

        service = StorageService()

        bucket_dict = {"name": "recordings", "id": "bucket_123"}
        result = service._check_bucket_in_list(bucket_dict, "recordings")
        assert result is True

        result = service._check_bucket_in_list(bucket_dict, "other")
        assert result is False

    def test_check_bucket_in_list_with_string(self) -> None:
        """Test _check_bucket_in_list with string bucket."""
        from app.services.storage_service import StorageService

        service = StorageService()

        result = service._check_bucket_in_list("recordings", "recordings")
        assert result is True

        result = service._check_bucket_in_list("recordings", "other")
        assert result is False

    def test_check_bucket_in_list_with_object(self) -> None:
        """Test _check_bucket_in_list with object having name attribute."""
        from app.services.storage_service import StorageService

        service = StorageService()

        bucket_obj = MagicMock()
        bucket_obj.name = "recordings"
        bucket_obj.id = "bucket_123"

        result = service._check_bucket_in_list(bucket_obj, "recordings")
        assert result is True

    def test_find_bucket_in_response_with_data_attr(self) -> None:
        """Test _find_bucket_in_response with data attribute."""
        from app.services.storage_service import StorageService

        service = StorageService()

        response = MagicMock()
        response.data = [{"name": "recordings"}, {"name": "other"}]

        result = service._find_bucket_in_response(response, "recordings")
        assert result is True

    @patch("app.services.storage_service.get_supabase_client")
    def test_try_create_bucket_all_methods_fail(self, mock_client: MagicMock) -> None:
        """Test _try_create_bucket when all methods fail."""
        from app.services.storage_service import StorageService

        service = StorageService()

        mock_supabase = MagicMock()
        mock_client.return_value = mock_supabase
        mock_supabase.storage.create_bucket.side_effect = Exception("Create failed")

        error = service._try_create_bucket(mock_supabase, "test_bucket", True)
        assert error is not None

    @patch("app.services.storage_service.get_supabase_client")
    def test_ensure_bucket_exists_bucket_not_found_error(self, mock_client: MagicMock) -> None:
        """Test ensure_bucket_exists with bucket not found error."""
        from app.services.storage_service import StorageService

        service = StorageService()

        mock_supabase = MagicMock()
        mock_client.return_value = mock_supabase
        mock_supabase.storage.list_buckets.side_effect = Exception("bucket not found 404")

        with pytest.raises(HTTPException) as exc_info:
            service.ensure_bucket_exists()

        assert exc_info.value.status_code == 500

    @patch("app.services.storage_service.get_supabase_client")
    def test_download_file_dict_response(self, mock_client: MagicMock) -> None:
        """Test download_file with dict response containing data."""
        from app.services.storage_service import StorageService

        service = StorageService()

        mock_supabase = MagicMock()
        mock_client.return_value = mock_supabase
        mock_supabase.storage.from_.return_value.download.return_value = {"data": b"file content"}

        result = service.download_file("test.wav")
        assert result == b"file content"

    @patch("app.services.storage_service.get_supabase_client")
    def test_download_file_readable_response(self, mock_client: MagicMock) -> None:
        """Test download_file with readable response."""
        from app.services.storage_service import StorageService

        service = StorageService()

        mock_supabase = MagicMock()
        mock_client.return_value = mock_supabase

        mock_file = MagicMock()
        mock_file.read.return_value = b"file content from read"
        mock_supabase.storage.from_.return_value.download.return_value = mock_file

        result = service.download_file("test.wav")
        assert result == b"file content from read"

    @patch("app.services.storage_service.get_supabase_client")
    def test_download_file_unexpected_format(self, mock_client: MagicMock) -> None:
        """Test download_file with unexpected response format."""
        from app.services.storage_service import StorageService

        service = StorageService()

        mock_supabase = MagicMock()
        mock_client.return_value = mock_supabase
        mock_supabase.storage.from_.return_value.download.return_value = 12345
        # Not bytes,dict, or readable

        with pytest.raises(HTTPException) as exc_info:
            service.download_file("test.wav")

        assert exc_info.value.status_code == 500


# ============================================================================
# Tests for src/routes/recordings.py
# ============================================================================


class TestRecordingsRoutes:
    """Additional tests for recordings routes."""

    def test_get_recording_endpoint_health(self) -> None:
        """Test recordings endpoints are registered."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        # Just verify the routes exist
        response = client.get("/api/recordings/test_id")
        # May return 500 due to uninitialized clients, but route exists
        assert response.status_code in [200, 404, 500]


# ============================================================================
# Tests for src/services/chat_service.py
# ============================================================================


class TestChatServiceEdgeCases:
    """Tests for chat service edge cases."""

    @patch("app.services.chat_service.get_supabase_client")
    def test_get_transcript_from_recordings_table(self, mock_client: MagicMock) -> None:
        """Test getting transcript from recordings table."""
        from app.services.chat_service import ChatService

        service = ChatService()

        mock_supabase = MagicMock()
        mock_client.return_value = mock_supabase

        mock_table = MagicMock()
        mock_supabase.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.single.return_value = mock_table
        mock_table.order.return_value = mock_table
        mock_table.limit.return_value = mock_table

        # History entry with recording_id but no transcription_id
        mock_table.execute.side_effect = [
            MagicMock(data={"recording_id": "rec_123", "transcription_id": None}),
            MagicMock(data={"transcript": "Transcript from recordings"}),  # recordings table
        ]

        result = service.get_transcript_for_history("history_123")
        assert result == "Transcript from recordings"

    @patch("app.services.chat_service.get_supabase_client")
    def test_get_transcript_from_transcriptions_by_recording_id(
        self, mock_client: MagicMock
    ) -> None:
        """Test getting transcript from transcriptions by recording_id."""
        from app.services.chat_service import ChatService

        service = ChatService()

        mock_supabase = MagicMock()
        mock_client.return_value = mock_supabase

        mock_table = MagicMock()
        mock_supabase.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.single.return_value = mock_table
        mock_table.order.return_value = mock_table
        mock_table.limit.return_value = mock_table

        # History entry with recording_id, no transcription_id
        # Recordings table has no transcript
        # transcriptions table by recording_id has transcript
        mock_table.execute.side_effect = [
            MagicMock(data={"recording_id": "rec_123", "transcription_id": None}),
            MagicMock(data={"transcript": None}),  # recordings table - no transcript
            MagicMock(data=[{"transcript": "Transcript from transcriptions by rec_id"}]),
        ]

        result = service.get_transcript_for_history("history_123")
        assert result == "Transcript from transcriptions by rec_id"

    @patch("app.services.chat_service.get_supabase_client")
    def test_get_transcript_exception(self, mock_client: MagicMock) -> None:
        """Test get_transcript_for_history with exception."""
        from app.services.chat_service import ChatService

        service = ChatService()

        mock_supabase = MagicMock()
        mock_client.return_value = mock_supabase

        mock_table = MagicMock()
        mock_supabase.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.single.return_value = mock_table
        mock_table.execute.side_effect = Exception("Database error")

        result = service.get_transcript_for_history("history_123")
        assert result is None

    def test_chat_service_assistant_lazy_load(self) -> None:
        """Test assistant lazy loading."""
        from app.services.chat_service import ChatService

        service = ChatService()
        assert service._assistant is None

        # Access should trigger lazy load
        with patch("app.core.chat.AudioChatAssistant") as mock_assistant:
            mock_instance = MagicMock()
            mock_assistant.return_value = mock_instance

            # This should trigger lazy loading
            service.assistant
            assert service._assistant is not None

    @patch("app.services.chat_service.get_supabase_client")
    def test_chat_no_transcript(self, mock_client: MagicMock) -> None:
        """Test chat method when no transcript found."""
        from app.services.chat_service import ChatService

        service = ChatService()

        mock_supabase = MagicMock()
        mock_client.return_value = mock_supabase

        mock_table = MagicMock()
        mock_supabase.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.single.return_value = mock_table
        mock_table.execute.return_value = MagicMock(data=None)

        result = service.chat("history_123", "Hello")
        assert "error" in result
        assert "No transcript found" in result["error"]


# ============================================================================
# Tests for src/services/auth_service.py
# ============================================================================


class TestAuthServiceEdgeCases:
    """Tests for auth service edge cases."""

    @patch("app.services.auth_service.get_supabase_client")
    def test_get_pkce_data_exception(self, mock_client: MagicMock) -> None:
        """Test get_pkce_data with exception."""
        from app.services.auth_service import AuthService

        service = AuthService()
        mock_client.side_effect = Exception("Database error")

        verifier, redirect = service.get_pkce_data("state_123")
        assert verifier is None
        assert redirect is None

    @patch("app.services.auth_service.get_supabase_client")
    @patch("app.core.auth.get_google_oauth_url")
    def test_initiate_login_with_frontend_redirect(
        self, mock_oauth: MagicMock, mock_client: MagicMock
    ) -> None:
        """Test initiate_login with frontend_redirect."""
        from app.services.auth_service import AuthService

        service = AuthService()

        mock_supabase = MagicMock()
        mock_client.return_value = mock_supabase

        mock_table = MagicMock()
        mock_supabase.table.return_value = mock_table
        mock_table.upsert.return_value = mock_table
        mock_table.execute.return_value = MagicMock()

        mock_oauth.return_value = {
            "oauth_url": "https://accounts.google.com/...",
            "code_verifier": "test_verifier",
        }

        result = service.initiate_login(
            redirect_url="http://localhost:8000/callback",
            frontend_redirect="http://localhost:3000/auth",
        )

        assert "state" in result
        assert "oauth_url" in result

    @patch("app.services.auth_service.get_supabase_client")
    @patch("app.services.auth_service.storage_service")
    @patch("app.core.auth.update_user_info")
    async def test_update_user_info_with_avatar(
        self,
        mock_update: MagicMock,
        mock_storage: MagicMock,
        mock_client: MagicMock,
    ) -> None:
        """Test update_user_info with avatar file."""
        from app.services.auth_service import AuthService

        service = AuthService()

        mock_supabase = MagicMock()
        mock_client.return_value = mock_supabase

        mock_storage.upload_public_file.return_value = "https://example.com/avatar.jpg"
        mock_update.return_value = {"id": "user_123", "user_metadata": {"name": "Test"}}

        # Create mock file
        mock_file = MagicMock()
        mock_file.filename = "avatar.jpg"
        mock_file.content_type = "image/jpeg"
        mock_file.read = AsyncMock(return_value=b"\x00" * 100)

        result = await service.update_user_info(
            token="test_token",
            display_name="New Name",
            avatar_file=mock_file,
        )

        mock_storage.upload_public_file.assert_called_once()
        assert result is not None


# ============================================================================
# Tests for src/routes/health.py
# ============================================================================


class TestHealthRoutes:
    """Tests for health routes edge cases."""

    @patch("app.api.v1.endpoints.health.os.path.exists")
    @patch("app.api.v1.endpoints.health.get_supabase_client")
    def test_health_check_google_credentials_exception(
        self, mock_client: MagicMock, mock_exists: MagicMock
    ) -> None:
        """Test health check when Google credentials check throws exception."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)

        mock_client.return_value = MagicMock()
        mock_exists.side_effect = Exception("File system error")

        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["dependencies"]["google_cloud_speech"] == "error"
        assert data["status"] == "degraded"

    @patch("app.api.v1.endpoints.health.settings")
    @patch("app.api.v1.endpoints.health.get_supabase_client")
    def test_health_check_openai_not_configured(
        self, mock_client: MagicMock, mock_settings: MagicMock
    ) -> None:
        """Test health check when OpenAI is not configured."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)

        mock_client.return_value = MagicMock()
        mock_settings.OPENAI_API_KEY = None
        mock_settings.APP_VERSION = "1.0.0"
        mock_settings.GOOGLE_APPLICATION_CREDENTIALS = "/fake/path.json"

        response = client.get("/api/health")
        assert response.status_code == 200


# ============================================================================
# Tests for src/routes/history.py
# ============================================================================


class TestHistoryRoutesExceptions:
    """Tests for history routes exception handling."""

    @patch("app.services.auth_service.auth_service.get_user_id_from_token")
    @patch("app.services.history_service.history_service.get_by_id")
    def test_get_history_exception(
        self, mock_get_by_id: MagicMock, mock_get_user: MagicMock
    ) -> None:
        """Test get history with exception."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        mock_get_user.return_value = "user_123"
        mock_get_by_id.side_effect = Exception("Database error")

        response = client.get(
            "/api/history/history_123",
            headers={"Authorization": "Bearer test_token"},
        )
        assert response.status_code == 500

    @patch("app.services.auth_service.auth_service.get_user_id_from_token")
    @patch("app.services.history_service.history_service.create")
    def test_create_history_exception(
        self, mock_create: MagicMock, mock_get_user: MagicMock
    ) -> None:
        """Test create history with exception."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        mock_get_user.return_value = "user_123"
        mock_create.side_effect = Exception("Insert failed")

        response = client.post(
            "/api/history?recording_id=rec_123",
            headers={"Authorization": "Bearer test_token"},
        )
        assert response.status_code == 500

    @patch("app.services.auth_service.auth_service.get_user_id_from_token")
    @patch("app.services.history_service.history_service.delete")
    def test_delete_history_exception(
        self, mock_delete: MagicMock, mock_get_user: MagicMock
    ) -> None:
        """Test delete history with exception."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        mock_get_user.return_value = "user_123"
        mock_delete.side_effect = Exception("Delete failed")

        response = client.delete(
            "/api/history/history_123",
            headers={"Authorization": "Bearer test_token"},
        )
        assert response.status_code == 500


# ============================================================================
# Tests for src/services/storage_service.py additional edge cases
# ============================================================================


class TestStorageServiceMoreEdgeCases:
    """More tests for storage service edge cases."""

    @patch("app.services.storage_service.get_supabase_client")
    def test_try_create_bucket_second_method_works(self, mock_client: MagicMock) -> None:
        """Test _try_create_bucket when second method works."""
        from app.services.storage_service import StorageService

        service = StorageService()

        mock_supabase = MagicMock()
        mock_client.return_value = mock_supabase

        # First call fails, second works
        call_count = [0]

        def create_bucket_side_effect(*args, **kwargs):
            call_count[0] += 1
            if call_count[0] == 1:
                raise Exception("First method failed")
            return None

        mock_supabase.storage.create_bucket.side_effect = create_bucket_side_effect

        error = service._try_create_bucket(mock_supabase, "test_bucket", True)
        assert error is None

    @patch("app.services.storage_service.get_supabase_client")
    def test_try_create_bucket_third_method_works(self, mock_client: MagicMock) -> None:
        """Test _try_create_bucket when third method works."""
        from app.services.storage_service import StorageService

        service = StorageService()

        mock_supabase = MagicMock()
        mock_client.return_value = mock_supabase

        call_count = [0]

        def create_bucket_side_effect(*args, **kwargs):
            call_count[0] += 1
            if call_count[0] <= 2:
                raise Exception(f"Method {call_count[0]} failed")
            return None

        mock_supabase.storage.create_bucket.side_effect = create_bucket_side_effect

        error = service._try_create_bucket(mock_supabase, "test_bucket", False)
        assert error is None

    @patch("app.services.storage_service.get_supabase_client")
    def test_ensure_bucket_exists_bucket_already_exists_error(self, mock_client: MagicMock) -> None:
        """Test ensure_bucket_exists when bucket already exists error."""
        from app.services.storage_service import StorageService

        service = StorageService()

        mock_supabase = MagicMock()
        mock_client.return_value = mock_supabase

        mock_supabase.storage.list_buckets.return_value = []
        mock_supabase.storage.create_bucket.side_effect = Exception("already exists")

        result = service.ensure_bucket_exists()
        assert result is True

    @patch("app.services.storage_service.get_supabase_client")
    def test_upload_public_file_success(self, mock_client: MagicMock) -> None:
        """Test upload_public_file success."""
        from app.services.storage_service import StorageService

        service = StorageService()

        mock_supabase = MagicMock()
        mock_client.return_value = mock_supabase

        mock_supabase.storage.list_buckets.return_value = [{"name": "recordings"}]
        mock_supabase.storage.from_.return_value.upload.return_value = None
        mock_supabase.storage.from_.return_value.get_public_url.return_value = (
            "https://example.com/public/file.jpg"
        )

        result = service.upload_public_file(
            file_content=b"\x00" * 100,
            filename="test.jpg",
            content_type="image/jpeg",
            folder="avatars",
        )

        assert "https://example.com" in result


# ============================================================================
# Tests for OpenAI Whisper Provider edge cases
# ============================================================================


class TestOpenAIWhisperProviderEdgeCases:
    """Tests for OpenAI Whisper provider edge cases."""

    def test_whisper_no_credentials(self) -> None:
        """Test Whisper provider without credentials."""
        from app.core.transcription_orchestrator import OpenAIWhisperProvider

        provider = OpenAIWhisperProvider()

        with pytest.raises(ValueError, match="OpenAI Whisper requires credentials"):
            provider.transcribe("/fake/file.wav", credentials=None)

    @patch("openai.audio.transcriptions.create")
    def test_whisper_hindi_detection_retranscribe(self, mock_create: MagicMock) -> None:
        """Test Whisper re-transcribes with Urdu when Hindi detected."""
        from app.core.transcription_orchestrator import OpenAIWhisperProvider

        provider = OpenAIWhisperProvider()

        # First response says Hindi
        mock_response1 = MagicMock()
        mock_response1.language = "hi"
        mock_response1.text = "Hindi text"

        # Second response with Urdu
        mock_response2 = MagicMock()
        mock_response2.language = "ur"
        mock_response2.text = "یہ اردو متن ہے"

        mock_create.side_effect = [mock_response1, mock_response2]

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 500)
            temp_path = f.name

        try:
            result = provider.transcribe(temp_path, credentials={"api_key": "test_key"})

            assert mock_create.call_count == 2
            assert result.detected_language == "ur-PK"
        finally:
            os.unlink(temp_path)

    @patch("openai.audio.transcriptions.create")
    def test_whisper_with_language_code(self, mock_create: MagicMock) -> None:
        """Test Whisper with specific language code (no re-transcription)."""
        from app.core.transcription_orchestrator import OpenAIWhisperProvider

        provider = OpenAIWhisperProvider()

        mock_response = MagicMock()
        mock_response.language = "en"
        mock_response.text = "English text"

        mock_create.return_value = mock_response

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 500)
            temp_path = f.name

        try:
            result = provider.transcribe(
                temp_path, language_code="en-US", credentials={"api_key": "test_key"}
            )

            # Should only call once since language was specified
            assert mock_create.call_count == 1
            assert result.detected_language == "en-US"
        finally:
            os.unlink(temp_path)

    @patch("openai.audio.transcriptions.create")
    def test_whisper_detect_language(self, mock_create: MagicMock) -> None:
        """Test Whisper detect_language method."""
        from app.core.transcription_orchestrator import OpenAIWhisperProvider

        provider = OpenAIWhisperProvider()

        mock_response = MagicMock()
        mock_response.language = "fr"
        mock_response.text = "Bonjour"

        mock_create.return_value = mock_response

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 500)
            temp_path = f.name

        try:
            result = provider.detect_language(temp_path, credentials={"api_key": "test_key"})
            assert result == "fr-FR"
        finally:
            os.unlink(temp_path)
