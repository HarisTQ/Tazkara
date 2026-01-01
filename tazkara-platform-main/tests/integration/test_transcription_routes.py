"""
Tests for src/routes/transcription.py - Transcription Endpoints.
"""

import json
from typing import Any, Dict
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient


class TestGetSupportedLanguagesEndpoint:
    """Test the GET /api/languages endpoint."""

    def test_get_supported_languages_success(self, mock_env_vars: None) -> None:
        """Test that get supported languages succeeds."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch(
                "app.services.transcription_service.transcription_service.get_supported_languages"
            ) as mock_get_langs:
                mock_get_langs.return_value = {
                    "en-US": "English (United States)",
                    "ur-PK": "Urdu (Pakistan)",
                }

                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.get("/api/languages")

                    assert response.status_code == 200
                    data = response.json()
                    assert "en-US" in data
                    assert "ur-PK" in data


class TestGetLanguageCodesEndpoint:
    """Test the GET /api/languages/codes endpoint."""

    def test_get_language_codes_success(self, mock_env_vars: None) -> None:
        """Test that get language codes succeeds."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch(
                "app.services.transcription_service.transcription_service.get_language_codes"
            ) as mock_get_codes:
                mock_get_codes.return_value = ["en-US", "ur-PK", "hi-IN"]

                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.get("/api/languages/codes")

                    assert response.status_code == 200
                    data = response.json()
                    assert "codes" in data
                    assert isinstance(data["codes"], list)


class TestDetectLanguageEndpoint:
    """Test the POST /api/detect-language endpoint."""

    def test_detect_language_success(self, mock_env_vars: None, sample_audio_bytes: bytes) -> None:
        """Test that detect language succeeds."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch(
                "app.services.transcription_service.transcription_service.detect_language"
            ) as mock_detect:
                mock_detect.return_value = "en-US"

                with patch("app.core.transcribe.get_language_name") as mock_get_name:
                    mock_get_name.return_value = "English (United States)"

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.post(
                            "/api/detect-language",
                            files={"file": ("test.wav", sample_audio_bytes, "audio/wav")},
                        )

                        assert response.status_code == 200
                        data = response.json()
                        assert "detected_language" in data
                        assert "language_name" in data

    def test_detect_language_with_region(
        self, mock_env_vars: None, sample_audio_bytes: bytes
    ) -> None:
        """Test that detect language accepts region hint."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch(
                "app.services.transcription_service.transcription_service.detect_language"
            ) as mock_detect:
                mock_detect.return_value = "ur-PK"

                with patch("app.core.transcribe.get_language_name") as mock_get_name:
                    mock_get_name.return_value = "Urdu (Pakistan)"

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.post(
                            "/api/detect-language",
                            files={"file": ("test.wav", sample_audio_bytes, "audio/wav")},
                            params={"region": "asia-south"},
                        )

                        assert response.status_code == 200
                        mock_detect.assert_called_once()


class TestTranscribeEndpoint:
    """Test the POST /api/transcribe endpoint."""

    def test_transcribe_success(self, mock_env_vars: None, sample_audio_bytes: bytes) -> None:
        """Test that transcribe succeeds."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch(
                "app.services.transcription_service.transcription_service.transcribe_file"
            ) as mock_transcribe:
                mock_transcribe.return_value = {
                    "transcript": "Hello world",
                    "detected_language": "en-US",
                    "confidence": 0.95,
                }

                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.post(
                        "/api/transcribe",
                        files={"file": ("test.wav", sample_audio_bytes, "audio/wav")},
                    )

                    assert response.status_code == 200
                    data = response.json()
                    assert "transcript" in data

    def test_transcribe_with_language_code(
        self, mock_env_vars: None, sample_audio_bytes: bytes
    ) -> None:
        """Test that transcribe accepts language code."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch(
                "app.services.transcription_service.transcription_service.transcribe_file"
            ) as mock_transcribe:
                mock_transcribe.return_value = {
                    "transcript": "Test transcript",
                    "detected_language": "ur-PK",
                    "confidence": 0.90,
                }

                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.post(
                        "/api/transcribe",
                        files={"file": ("test.wav", sample_audio_bytes, "audio/wav")},
                        params={"language_code": "ur-PK"},
                    )

                    assert response.status_code == 200
                    call_kwargs = mock_transcribe.call_args.kwargs
                    assert call_kwargs["language_code"] == "ur-PK"

    def test_transcribe_with_auto_detect(
        self, mock_env_vars: None, sample_audio_bytes: bytes
    ) -> None:
        """Test that transcribe accepts auto_detect parameter."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch(
                "app.services.transcription_service.transcription_service.transcribe_file"
            ) as mock_transcribe:
                mock_transcribe.return_value = {
                    "transcript": "Auto detected transcript",
                    "detected_language": "en-US",
                    "confidence": 0.92,
                }

                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.post(
                        "/api/transcribe",
                        files={"file": ("test.wav", sample_audio_bytes, "audio/wav")},
                        params={"auto_detect": True},
                    )

                    assert response.status_code == 200
                    call_kwargs = mock_transcribe.call_args.kwargs
                    assert call_kwargs["auto_detect"] is True

    def test_transcribe_error(self, mock_env_vars: None, sample_audio_bytes: bytes) -> None:
        """Test that transcribe handles errors."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch(
                "app.services.transcription_service.transcription_service.transcribe_file"
            ) as mock_transcribe:
                mock_transcribe.side_effect = Exception("Transcription failed")

                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.post(
                        "/api/transcribe",
                        files={"file": ("test.wav", sample_audio_bytes, "audio/wav")},
                    )

                    assert response.status_code == 500


class TestTranscribeRecordingEndpoint:
    """Test the POST /api/transcribe/recording/{recording_id} endpoint."""

    def test_transcribe_recording_success(
        self, mock_env_vars: None, sample_transcription_data: Dict[str, Any]
    ) -> None:
        """Test that transcribe recording succeeds."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch(
                "app.services.transcription_service.transcription_service.transcribe_recording"
            ) as mock_transcribe:
                mock_transcribe.return_value = sample_transcription_data

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = "test-user-id"

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.post(
                            "/api/transcribe/recording/test-recording-id",
                            headers={"Authorization": "Bearer test-token"},
                        )

                        assert response.status_code == 200

    def test_transcribe_recording_not_found(self, mock_env_vars: None) -> None:
        """Test that transcribe recording returns 404 when not found."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch(
                "app.services.transcription_service.transcription_service.transcribe_recording"
            ) as mock_transcribe:
                mock_transcribe.side_effect = ValueError("Recording not found")

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = "test-user-id"

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.post(
                            "/api/transcribe/recording/non-existent-id",
                            headers={"Authorization": "Bearer test-token"},
                        )

                        assert response.status_code == 404


class TestListProvidersEndpoint:
    """Test the GET /api/transcription/providers endpoint."""

    def test_list_providers_success(self, mock_env_vars: None) -> None:
        """Test that list providers succeeds."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch(
                "app.services.transcription_service.transcription_service.get_available_providers"
            ) as mock_get_available:
                mock_get_available.return_value = ["google", "openai_whisper"]

                with patch(
                    "app.services.transcription_service.transcription_service.get_provider_info"
                ) as mock_get_info:
                    mock_get_info.return_value = {
                        "google": {"name": "Google Cloud Speech"},
                        "openai_whisper": {"name": "OpenAI Whisper"},
                    }

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.get("/api/transcription/providers")

                        assert response.status_code == 200
                        data = response.json()
                        assert "available" in data
                        assert "all" in data


class TestOrchestratorEndpoint:
    """Test the POST /api/transcription/orchestrator endpoint."""

    def test_orchestrator_success(self, mock_env_vars: None, sample_audio_bytes: bytes) -> None:
        """Test that orchestrator endpoint succeeds."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch(
                "app.services.transcription_service.transcription_service.transcribe_with_provider"
            ) as mock_transcribe:
                mock_transcribe.return_value = {
                    "transcript": "Test transcript",
                    "provider": "openai_whisper",
                    "confidence": 0.95,
                }

                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    config = json.dumps({"provider": "openai_whisper"})
                    response = client.post(
                        "/api/transcription/orchestrator",
                        files={"file": ("test.wav", sample_audio_bytes, "audio/wav")},
                        data={"config": config},
                    )

                    assert response.status_code == 200

    def test_orchestrator_invalid_config(
        self, mock_env_vars: None, sample_audio_bytes: bytes
    ) -> None:
        """Test that orchestrator returns error for invalid config."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            from app.core.config import get_supabase_client

            get_supabase_client.cache_clear()

            from app.main import app

            with TestClient(app) as client:
                response = client.post(
                    "/api/transcription/orchestrator",
                    files={"file": ("test.wav", sample_audio_bytes, "audio/wav")},
                    data={"config": "invalid-json"},
                )

                # Returns 400 or 500 depending on error handling
                assert response.status_code in [400, 500]

    def test_orchestrator_missing_provider(
        self, mock_env_vars: None, sample_audio_bytes: bytes
    ) -> None:
        """Test that orchestrator returns 400 when provider is missing."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            from app.core.config import get_supabase_client

            get_supabase_client.cache_clear()

            from app.main import app

            with TestClient(app) as client:
                config = json.dumps({"language_code": "en-US"})  # No provider
                response = client.post(
                    "/api/transcription/orchestrator",
                    files={"file": ("test.wav", sample_audio_bytes, "audio/wav")},
                    data={"config": config},
                )

                assert response.status_code == 400


class TestOrchestratorRecordingEndpoint:
    """Test the POST /api/transcription/orchestrator/recording/{recording_id} endpoint."""

    def test_orchestrator_recording_success(
        self, mock_env_vars: None, sample_transcription_data: Dict[str, Any]
    ) -> None:
        """Test that orchestrator recording endpoint succeeds."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch(
                "app.services.transcription_service.transcription_service.transcribe_recording"
            ) as mock_transcribe:
                mock_transcribe.return_value = sample_transcription_data

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = "test-user-id"

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.post(
                            "/api/transcription/orchestrator/recording/test-recording-id",
                            json={"provider": "openai_whisper"},
                            headers={"Authorization": "Bearer test-token"},
                        )

                        assert response.status_code == 200

    def test_orchestrator_recording_with_credentials(
        self, mock_env_vars: None, sample_transcription_data: Dict[str, Any]
    ) -> None:
        """Test that orchestrator recording endpoint accepts credentials."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch(
                "app.services.transcription_service.transcription_service.transcribe_recording"
            ) as mock_transcribe:
                mock_transcribe.return_value = sample_transcription_data

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = "test-user-id"

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.post(
                            "/api/transcription/orchestrator/recording/test-recording-id",
                            json={
                                "provider": "openai_whisper",
                                "credentials": {"api_key": "test-key"},
                            },
                            headers={"Authorization": "Bearer test-token"},
                        )

                        assert response.status_code == 200
                        call_kwargs = mock_transcribe.call_args.kwargs
                        assert call_kwargs["credentials"] == {"api_key": "test-key"}
