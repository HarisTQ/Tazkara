"""
Extended tests for src/core/transcription_orchestrator.py - Transcription Orchestrator.
"""

import os
import tempfile
from unittest.mock import MagicMock, patch

import pytest

from app.core.transcription_orchestrator import (
    AssemblyAIProvider,
    AWSTranscribeProvider,
    AzureSpeechProvider,
    GoogleSpeechProvider,
    OpenAIWhisperProvider,
    TranscriptionOrchestrator,
    TranscriptionProvider,
    TranscriptionResult,
    UpliftAiProvider,
    get_available_providers,
    get_provider_info,
    transcribe,
)


class TestTranscriptionResult:
    """Test TranscriptionResult class."""

    def test_transcription_result_init(self) -> None:
        """Test TranscriptionResult initialization."""
        result = TranscriptionResult(
            transcript="Test transcript",
            detected_language="en-US",
            language_name="English (United States)",
            confidence=0.95,
            provider="google",
        )

        assert result.transcript == "Test transcript"
        assert result.detected_language == "en-US"
        assert result.language_name == "English (United States)"
        assert result.confidence == 0.95
        assert result.provider == "google"
        assert result.metadata == {}

    def test_transcription_result_with_metadata(self) -> None:
        """Test TranscriptionResult with metadata."""
        result = TranscriptionResult(
            transcript="Test",
            detected_language="ur-PK",
            language_name="Urdu",
            confidence=0.9,
            provider="openai_whisper",
            metadata={"model": "whisper-1"},
        )

        assert result.metadata == {"model": "whisper-1"}

    def test_transcription_result_to_dict(self) -> None:
        """Test TranscriptionResult.to_dict() method."""
        result = TranscriptionResult(
            transcript="Test",
            detected_language="en-US",
            language_name="English",
            confidence=0.95,
            provider="google",
            metadata={"key": "value"},
        )

        result_dict = result.to_dict()

        assert result_dict["transcript"] == "Test"
        assert result_dict["detected_language"] == "en-US"
        assert result_dict["language_name"] == "English"
        assert result_dict["confidence"] == 0.95
        assert result_dict["provider"] == "google"
        assert result_dict["metadata"] == {"key": "value"}


class TestTranscriptionProvider:
    """Test TranscriptionProvider enum."""

    def test_provider_values(self) -> None:
        """Test provider enum values."""
        assert TranscriptionProvider.GOOGLE == "google"
        assert TranscriptionProvider.OPENAI_WHISPER == "openai_whisper"
        assert TranscriptionProvider.ASSEMBLYAI == "assemblyai"
        assert TranscriptionProvider.AWS_TRANSCRIBE == "aws_transcribe"
        assert TranscriptionProvider.AZURE_SPEECH == "azure_speech"
        assert TranscriptionProvider.UPLIFT_AI == "uplift_ai"


class TestGoogleSpeechProvider:
    """Test GoogleSpeechProvider class."""

    def test_init(self) -> None:
        """Test GoogleSpeechProvider initialization."""
        provider = GoogleSpeechProvider()
        assert provider.provider_name == TranscriptionProvider.GOOGLE

    def test_get_supported_languages(self) -> None:
        """Test getting supported languages."""
        provider = GoogleSpeechProvider()
        languages = provider.get_supported_languages()

        assert isinstance(languages, list)
        assert len(languages) > 0
        assert "en-US" in languages
        assert "ur-PK" in languages

    @patch("os.path.exists")
    def test_is_available_true(self, mock_exists: MagicMock) -> None:
        """Test is_available when credentials exist."""
        mock_exists.return_value = True
        provider = GoogleSpeechProvider()

        assert provider.is_available() is True

    @patch("os.path.exists")
    def test_is_available_false(self, mock_exists: MagicMock) -> None:
        """Test is_available when credentials don't exist."""
        mock_exists.return_value = False
        provider = GoogleSpeechProvider()

        assert provider.is_available() is False

    @patch("app.core.transcription_orchestrator.google_transcribe")
    def test_transcribe(self, mock_transcribe: MagicMock) -> None:
        """Test transcribe method."""
        mock_transcribe.transcribe.return_value = {
            "transcript": "Test text",
            "detected_language": "en-US",
            "language_name": "English",
            "confidence": 0.95,
        }

        provider = GoogleSpeechProvider()
        result = provider.transcribe("/path/to/file.wav")

        assert result.transcript == "Test text"
        assert result.provider == "google"

    @patch("app.core.transcription_orchestrator.google_transcribe")
    def test_detect_language(self, mock_transcribe: MagicMock) -> None:
        """Test detect_language method."""
        mock_transcribe.detect_language.return_value = "ur-PK"

        provider = GoogleSpeechProvider()
        result = provider.detect_language("/path/to/file.wav")

        assert result == "ur-PK"


class TestOpenAIWhisperProvider:
    """Test OpenAIWhisperProvider class."""

    def test_init(self) -> None:
        """Test OpenAIWhisperProvider initialization."""
        provider = OpenAIWhisperProvider()
        assert provider.provider_name == TranscriptionProvider.OPENAI_WHISPER

    def test_get_supported_languages(self) -> None:
        """Test getting supported languages."""
        provider = OpenAIWhisperProvider()
        languages = provider.get_supported_languages()

        assert isinstance(languages, list)
        assert "en" in languages
        assert "ur" in languages

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"})
    def test_is_available_true(self) -> None:
        """Test is_available when API key exists."""
        provider = OpenAIWhisperProvider()
        assert provider.is_available() is True

    @patch.dict(os.environ, {}, clear=True)
    def test_is_available_false(self) -> None:
        """Test is_available when API key doesn't exist."""
        provider = OpenAIWhisperProvider()
        assert provider.is_available() is False

    def test_transcribe_no_credentials(self) -> None:
        """Test transcribe without credentials."""
        provider = OpenAIWhisperProvider()

        with pytest.raises(ValueError, match="api_key"):
            provider.transcribe("/path/to/file.wav")

    @patch("openai.audio.transcriptions.create")
    def test_transcribe_success(self, mock_create: MagicMock) -> None:
        """Test successful transcription."""
        mock_response = MagicMock()
        mock_response.text = "Transcribed text"
        mock_response.language = "en"
        mock_create.return_value = mock_response

        provider = OpenAIWhisperProvider()

        # Create temp file
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            temp_path = f.name
            f.write(b"\x00" * 1000)

        try:
            result = provider.transcribe(temp_path, credentials={"api_key": "test-key"})

            assert result.transcript == "Transcribed text"
            assert result.provider == "openai_whisper"
        finally:
            os.unlink(temp_path)


class TestAssemblyAIProvider:
    """Test AssemblyAIProvider class."""

    def test_init(self) -> None:
        """Test AssemblyAIProvider initialization."""
        provider = AssemblyAIProvider()
        assert provider.provider_name == TranscriptionProvider.ASSEMBLYAI
        assert "assemblyai.com" in provider.base_url

    def test_get_supported_languages(self) -> None:
        """Test getting supported languages."""
        provider = AssemblyAIProvider()
        languages = provider.get_supported_languages()

        assert isinstance(languages, list)
        assert "en-US" in languages

    @patch.dict(os.environ, {"ASSEMBLYAI_API_KEY": "test-key"})
    def test_is_available_true(self) -> None:
        """Test is_available when API key exists."""
        provider = AssemblyAIProvider()
        assert provider.is_available() is True

    def test_transcribe_no_credentials(self) -> None:
        """Test transcribe without credentials."""
        provider = AssemblyAIProvider()

        with pytest.raises(ValueError, match="api_key"):
            provider.transcribe("/path/to/file.wav")


class TestAWSTranscribeProvider:
    """Test AWSTranscribeProvider class."""

    def test_init(self) -> None:
        """Test AWSTranscribeProvider initialization."""
        provider = AWSTranscribeProvider()
        assert provider.provider_name == TranscriptionProvider.AWS_TRANSCRIBE

    def test_transcribe_not_implemented(self) -> None:
        """Test transcribe raises NotImplementedError."""
        provider = AWSTranscribeProvider()

        with pytest.raises(NotImplementedError, match="not yet implemented"):
            provider.transcribe("/path/to/file.wav")

    def test_detect_language_not_implemented(self) -> None:
        """Test detect_language raises NotImplementedError."""
        provider = AWSTranscribeProvider()

        with pytest.raises(NotImplementedError):
            provider.detect_language("/path/to/file.wav")

    def test_get_supported_languages(self) -> None:
        """Test getting supported languages."""
        provider = AWSTranscribeProvider()
        languages = provider.get_supported_languages()

        assert isinstance(languages, list)
        assert "en-US" in languages

    @patch.dict(
        os.environ,
        {"AWS_ACCESS_KEY_ID": "key", "AWS_SECRET_ACCESS_KEY": "secret"},
    )
    def test_is_available_true(self) -> None:
        """Test is_available when credentials exist."""
        provider = AWSTranscribeProvider()
        assert provider.is_available() is True


class TestAzureSpeechProvider:
    """Test AzureSpeechProvider class."""

    def test_init(self) -> None:
        """Test AzureSpeechProvider initialization."""
        provider = AzureSpeechProvider()
        assert provider.provider_name == TranscriptionProvider.AZURE_SPEECH

    def test_transcribe_not_implemented(self) -> None:
        """Test transcribe raises NotImplementedError."""
        provider = AzureSpeechProvider()

        with pytest.raises(NotImplementedError, match="not yet implemented"):
            provider.transcribe("/path/to/file.wav")

    def test_detect_language_not_implemented(self) -> None:
        """Test detect_language raises NotImplementedError."""
        provider = AzureSpeechProvider()

        with pytest.raises(NotImplementedError):
            provider.detect_language("/path/to/file.wav")

    def test_get_supported_languages(self) -> None:
        """Test getting supported languages."""
        provider = AzureSpeechProvider()
        languages = provider.get_supported_languages()

        assert isinstance(languages, list)
        assert len(languages) > 30  # Azure supports many languages

    @patch.dict(
        os.environ,
        {"AZURE_SPEECH_KEY": "key", "AZURE_SPEECH_REGION": "eastus"},
    )
    def test_is_available_true(self) -> None:
        """Test is_available when credentials exist."""
        provider = AzureSpeechProvider()
        assert provider.is_available() is True


class TestUpliftAiProvider:
    """Test UpliftAiProvider class."""

    def test_init(self) -> None:
        """Test UpliftAiProvider initialization."""
        provider = UpliftAiProvider()
        assert provider.provider_name == TranscriptionProvider.UPLIFT_AI
        assert "upliftai.org" in provider.base_url

    def test_get_supported_languages(self) -> None:
        """Test getting supported languages."""
        provider = UpliftAiProvider()
        languages = provider.get_supported_languages()

        assert languages == ["ur"]  # Only Urdu

    def test_transcribe_no_credentials(self) -> None:
        """Test transcribe without credentials."""
        provider = UpliftAiProvider()

        with pytest.raises(ValueError, match="api_key"):
            provider.transcribe("/path/to/file.wav")

    @patch.dict(os.environ, {"UPLIFTAI_KEY": "test-key"})
    def test_is_available_true(self) -> None:
        """Test is_available when API key exists."""
        provider = UpliftAiProvider()
        assert provider.is_available() is True


class TestTranscriptionOrchestrator:
    """Test TranscriptionOrchestrator class."""

    def test_init_default_provider(self) -> None:
        """Test orchestrator with default provider."""
        orch = TranscriptionOrchestrator()
        assert orch.default_provider == TranscriptionProvider.GOOGLE

    def test_init_custom_provider(self) -> None:
        """Test orchestrator with custom default provider."""
        orch = TranscriptionOrchestrator(default_provider=TranscriptionProvider.OPENAI_WHISPER)
        assert orch.default_provider == TranscriptionProvider.OPENAI_WHISPER

    def test_all_providers_registered(self) -> None:
        """Test all providers are registered."""
        orch = TranscriptionOrchestrator()

        assert TranscriptionProvider.GOOGLE in orch.providers
        assert TranscriptionProvider.OPENAI_WHISPER in orch.providers
        assert TranscriptionProvider.ASSEMBLYAI in orch.providers
        assert TranscriptionProvider.AWS_TRANSCRIBE in orch.providers
        assert TranscriptionProvider.AZURE_SPEECH in orch.providers
        assert TranscriptionProvider.UPLIFT_AI in orch.providers

    @patch.object(GoogleSpeechProvider, "is_available", return_value=True)
    def test_get_provider_success(self, mock_available: MagicMock) -> None:
        """Test getting an available provider."""
        orch = TranscriptionOrchestrator()
        provider = orch.get_provider(TranscriptionProvider.GOOGLE)

        assert isinstance(provider, GoogleSpeechProvider)

    @patch.object(GoogleSpeechProvider, "is_available", return_value=False)
    def test_get_provider_not_available(self, mock_available: MagicMock) -> None:
        """Test getting an unavailable provider."""
        orch = TranscriptionOrchestrator()

        with pytest.raises(ValueError, match="not available"):
            orch.get_provider(TranscriptionProvider.GOOGLE)

    def test_get_provider_skip_availability_check(self) -> None:
        """Test getting provider with skip_availability_check."""
        orch = TranscriptionOrchestrator()
        provider = orch.get_provider(
            TranscriptionProvider.OPENAI_WHISPER, skip_availability_check=True
        )

        assert isinstance(provider, OpenAIWhisperProvider)

    def test_get_all_providers(self) -> None:
        """Test getting all provider names."""
        orch = TranscriptionOrchestrator()
        all_providers = orch.get_all_providers()

        assert isinstance(all_providers, list)
        assert "google" in all_providers
        assert "openai_whisper" in all_providers

    @patch.object(GoogleSpeechProvider, "is_available", return_value=True)
    @patch.object(OpenAIWhisperProvider, "is_available", return_value=False)
    def test_get_available_providers(self, mock_openai: MagicMock, mock_google: MagicMock) -> None:
        """Test getting available providers."""
        orch = TranscriptionOrchestrator()
        available = orch.get_available_providers()

        assert "google" in available
        assert "openai_whisper" not in available

    @patch.object(GoogleSpeechProvider, "is_available", return_value=True)
    def test_get_provider_info_single(self, mock_available: MagicMock) -> None:
        """Test getting info for a single provider."""
        orch = TranscriptionOrchestrator()
        info = orch.get_provider_info(TranscriptionProvider.GOOGLE)

        assert info["name"] == "google"
        assert "available" in info
        assert "supported_languages_count" in info

    def test_get_provider_info_all(self) -> None:
        """Test getting info for all providers."""
        orch = TranscriptionOrchestrator()
        info = orch.get_provider_info()

        assert isinstance(info, dict)
        assert "google" in info
        assert "openai_whisper" in info

    @patch.object(GoogleSpeechProvider, "is_available", return_value=True)
    @patch.object(GoogleSpeechProvider, "transcribe")
    def test_transcribe_success(
        self, mock_transcribe: MagicMock, mock_available: MagicMock
    ) -> None:
        """Test successful transcription."""
        mock_transcribe.return_value = TranscriptionResult(
            transcript="Test",
            detected_language="en-US",
            language_name="English",
            confidence=0.95,
            provider="google",
        )

        orch = TranscriptionOrchestrator()
        result = orch.transcribe("/path/to/file.wav")

        assert result.transcript == "Test"

    @patch.object(GoogleSpeechProvider, "is_available", return_value=True)
    @patch.object(GoogleSpeechProvider, "detect_language", return_value="ur-PK")
    def test_detect_language(self, mock_detect: MagicMock, mock_available: MagicMock) -> None:
        """Test language detection."""
        orch = TranscriptionOrchestrator()
        result = orch.detect_language("/path/to/file.wav")

        assert result == "ur-PK"


class TestConvenienceFunctions:
    """Test module-level convenience functions."""

    @patch.object(TranscriptionOrchestrator, "transcribe")
    def test_transcribe_function(self, mock_transcribe: MagicMock) -> None:
        """Test transcribe convenience function."""
        mock_transcribe.return_value = TranscriptionResult(
            transcript="Test",
            detected_language="en-US",
            language_name="English",
            confidence=0.95,
            provider="google",
        )

        result = transcribe("/path/to/file.wav")

        assert result["transcript"] == "Test"
        assert result["provider"] == "google"

    def test_get_available_providers_function(self) -> None:
        """Test get_available_providers convenience function."""
        result = get_available_providers()
        assert isinstance(result, list)

    def test_get_provider_info_function(self) -> None:
        """Test get_provider_info convenience function."""
        result = get_provider_info()
        assert isinstance(result, dict)
        assert "google" in result
