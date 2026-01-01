"""
Extended tests for src/core/transcribe.py - Transcription Core Functions.
"""

import os
import tempfile
import wave

# from typing import Any, List
from unittest.mock import MagicMock, patch

import pytest

from app.core.transcribe import (
    SUPPORTED_LANGUAGES,
    _create_recognition_config,
    _detect_language_from_text,
    _get_client,
    _get_region_languages,
    _process_recognition_results,
    detect_language,
    get_all_language_codes,
    get_language_name,
    transcribe,
)


class TestSupportedLanguages:
    """Test SUPPORTED_LANGUAGES constant."""

    def test_supported_languages_has_urdu(self) -> None:
        """Test that Urdu is in supported languages."""
        assert "ur-PK" in SUPPORTED_LANGUAGES
        assert "ur-IN" in SUPPORTED_LANGUAGES

    def test_supported_languages_has_english(self) -> None:
        """Test that English variants are in supported languages."""
        assert "en-US" in SUPPORTED_LANGUAGES
        assert "en-GB" in SUPPORTED_LANGUAGES

    def test_supported_languages_has_south_asian(self) -> None:
        """Test that South Asian languages are supported."""
        assert "hi-IN" in SUPPORTED_LANGUAGES
        assert "bn-IN" in SUPPORTED_LANGUAGES
        assert "ta-IN" in SUPPORTED_LANGUAGES


class TestGetLanguageName:
    """Test get_language_name function."""

    def test_get_language_name_known(self) -> None:
        """Test getting name for known language."""
        assert "English" in get_language_name("en-US")
        assert "Urdu" in get_language_name("ur-PK")

    def test_get_language_name_unknown(self) -> None:
        """Test getting name for unknown language."""
        result = get_language_name("xx-XX")
        assert "Unknown" in result
        assert "xx-XX" in result


class TestGetAllLanguageCodes:
    """Test get_all_language_codes function."""

    def test_get_all_language_codes(self) -> None:
        """Test that all language codes are returned."""
        codes = get_all_language_codes()
        assert isinstance(codes, list)
        assert "en-US" in codes
        assert "ur-PK" in codes


class TestDetectLanguageFromText:
    """Test _detect_language_from_text function."""

    def test_detect_english_text(self) -> None:
        """Test detecting English from Latin text."""
        result = _detect_language_from_text("Hello world, this is a test message in English.")
        assert result == "en-US"

    def test_detect_urdu_text(self) -> None:
        """Test detecting Urdu from Arabic script."""
        # Urdu text using Arabic script
        result = _detect_language_from_text("یہ اردو میں ایک پیغام ہے")
        assert result == "ur-PK"

    def test_detect_hindi_text(self) -> None:
        """Test detecting Hindi from Devanagari script."""
        result = _detect_language_from_text("यह हिंदी में एक संदेश है")
        assert result == "hi-IN"

    def test_detect_chinese_text(self) -> None:
        """Test detecting Chinese from Chinese characters."""
        result = _detect_language_from_text("这是一条中文消息")
        assert result == "zh-CN"

    def test_detect_korean_text(self) -> None:
        """Test detecting Korean from Hangul."""
        result = _detect_language_from_text("안녕하세요 이것은 한국어 메시지입니다")
        assert result == "ko-KR"

    def test_detect_japanese_text(self) -> None:
        """Test detecting Japanese from Japanese script."""
        result = _detect_language_from_text("こんにちは、これは日本語のメッセージです")
        assert result == "ja-JP"

    def test_detect_empty_text(self) -> None:
        """Test detection with empty text."""
        assert _detect_language_from_text("") is None
        assert _detect_language_from_text("   ") is None

    def test_detect_short_text(self) -> None:
        """Test detection with very short text."""
        assert _detect_language_from_text("Hi") is None
        assert _detect_language_from_text("abc") is None

    def test_detect_mixed_text(self) -> None:
        """Test detection with mixed script (should return None)."""
        # Mixed text doesn't have 80% of any single script
        result = _detect_language_from_text("Hello مرحبا こんにちは")
        # May return None or one of the languages depending on proportions
        assert result is None or result in ["en-US", "ur-PK", "ja-JP"]


class TestGetRegionLanguages:
    """Test _get_region_languages function."""

    def test_asia_east_region(self) -> None:
        """Test language config for Asia East region."""
        primary, alternatives = _get_region_languages("asia-east")
        assert primary == "ko-KR"
        assert "ja-JP" in alternatives
        assert "zh-CN" in alternatives

    def test_asia_south_region(self) -> None:
        """Test language config for Asia South region."""
        primary, alternatives = _get_region_languages("asia-south")
        assert primary == "hi-IN"
        assert "ur-PK" in alternatives

    def test_middle_east_region(self) -> None:
        """Test language config for Middle East region."""
        primary, alternatives = _get_region_languages("middle-east")
        assert primary == "ar-SA"
        assert "fa-IR" in alternatives

    def test_europe_region(self) -> None:
        """Test language config for Europe region."""
        primary, alternatives = _get_region_languages("europe")
        assert primary == "en-US"
        assert "es-ES" in alternatives
        assert "fr-FR" in alternatives

    def test_default_region(self) -> None:
        """Test language config for default/unknown region."""
        primary, alternatives = _get_region_languages(None)
        assert primary == "en-US"
        assert isinstance(alternatives, list)
        assert len(alternatives) > 0


class TestCreateRecognitionConfig:
    """Test _create_recognition_config function."""

    @patch("app.core.transcribe.RecognitionConfig")
    def test_create_config_auto_detect(self, mock_config: MagicMock) -> None:
        """Test creating config with auto-detect enabled."""
        mock_config.AudioEncoding.LINEAR16 = 1

        _create_recognition_config(
            sample_rate=16000,
            auto_detect=True,
            language_code=None,
            alternative_languages=None,
            region=None,
        )

        mock_config.assert_called_once()
        call_kwargs = mock_config.call_args.kwargs
        assert call_kwargs["sample_rate_hertz"] == 16000
        assert call_kwargs["language_code"] == "en-US"  # Default for auto

    @patch("app.core.transcribe.RecognitionConfig")
    def test_create_config_specific_language(self, mock_config: MagicMock) -> None:
        """Test creating config with specific language."""
        mock_config.AudioEncoding.LINEAR16 = 1

        _create_recognition_config(
            sample_rate=16000,
            auto_detect=False,
            language_code="ur-PK",
            alternative_languages=["en-US"],
            region=None,
        )

        call_kwargs = mock_config.call_args.kwargs
        assert call_kwargs["language_code"] == "ur-PK"
        assert "en-US" in call_kwargs["alternative_language_codes"]


class TestProcessRecognitionResults:
    """Test _process_recognition_results function."""

    def test_process_results_success(self) -> None:
        """Test processing recognition results."""
        mock_result = MagicMock()
        mock_alt = MagicMock()
        mock_alt.transcript = "Hello world"
        mock_alt.confidence = 0.95
        mock_alt.language_code = "en-US"
        mock_result.alternatives = [mock_alt]

        mock_response = MagicMock()
        mock_response.results = [mock_result]

        transcript, confidence, count, lang = _process_recognition_results(mock_response, None)

        assert "Hello world" in transcript
        assert confidence == 0.95
        assert count == 1
        assert lang == "en-US"

    def test_process_results_no_language_attr(self) -> None:
        """Test processing results without language_code attribute."""
        mock_result = MagicMock()
        mock_alt = MagicMock(spec=["transcript", "confidence"])
        mock_alt.transcript = "Test text"
        mock_alt.confidence = 0.9
        mock_result.alternatives = [mock_alt]

        mock_response = MagicMock()
        mock_response.results = [mock_result]

        transcript, confidence, count, lang = _process_recognition_results(mock_response, "ur-PK")

        assert "Test text" in transcript
        assert lang == "ur-PK"  # Should keep the provided language


class TestGetClient:
    """Test _get_client function."""

    def test_get_client_with_provided_client(self) -> None:
        """Test getting client when one is provided."""
        mock_client = MagicMock()
        result = _get_client(mock_client)
        assert result == mock_client

    @patch("app.core.transcribe._global_client", None)
    def test_get_client_no_client_available(self) -> None:
        """Test exception when no client is available."""
        with pytest.raises(ValueError, match="No Google Cloud credentials"):
            _get_client(None)


class TestDetectLanguage:
    """Test detect_language function."""

    def test_detect_language_file_not_found(self) -> None:
        """Test detect_language with non-existent file."""
        with pytest.raises(FileNotFoundError):
            detect_language("/nonexistent/file.wav")

    @patch("app.core.transcribe._get_client")
    def test_detect_language_success(self, mock_get_client: MagicMock) -> None:
        """Test successful language detection."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        # Create mock response
        mock_result = MagicMock()
        mock_alt = MagicMock()
        mock_alt.language_code = "ur-PK"
        mock_result.alternatives = [mock_alt]

        mock_response = MagicMock()
        mock_response.results = [mock_result]
        mock_client.recognize.return_value = mock_response

        # Create a temporary WAV file
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            temp_path = f.name
            # Write a minimal valid WAV file
            with wave.open(temp_path, "w") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(16000)
                wf.writeframes(b"\x00" * 32000)  # 1 second of silence

        try:
            result = detect_language(temp_path)
            assert result == "ur-PK"
        finally:
            os.unlink(temp_path)

    @patch("app.core.transcribe._get_client")
    def test_detect_language_no_results(self, mock_get_client: MagicMock) -> None:
        """Test language detection with no results (fallback to primary)."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        mock_response = MagicMock()
        mock_response.results = []
        mock_client.recognize.return_value = mock_response

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            temp_path = f.name
            with wave.open(temp_path, "w") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(16000)
                wf.writeframes(b"\x00" * 32000)

        try:
            result = detect_language(temp_path)
            assert result == "en-US"  # Default fallback
        finally:
            os.unlink(temp_path)


class TestTranscribe:
    """Test transcribe function."""

    def test_transcribe_file_not_found(self) -> None:
        """Test transcribe with non-existent file."""
        with pytest.raises(FileNotFoundError):
            transcribe("/nonexistent/file.wav")

    @patch("app.core.transcribe._get_client")
    def test_transcribe_success(self, mock_get_client: MagicMock) -> None:
        """Test successful transcription."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        # Create mock response
        mock_result = MagicMock()
        mock_alt = MagicMock()
        mock_alt.transcript = "Hello from transcription"
        mock_alt.confidence = 0.95
        mock_alt.language_code = "en-US"
        mock_result.alternatives = [mock_alt]

        mock_response = MagicMock()
        mock_response.results = [mock_result]
        mock_client.recognize.return_value = mock_response

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            temp_path = f.name
            with wave.open(temp_path, "w") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(16000)
                wf.writeframes(b"\x00" * 32000)

        try:
            result = transcribe(temp_path, language_code="en-US")

            assert result["transcript"] == "Hello from transcription"
            assert result["detected_language"] == "en-US"
            assert result["confidence"] == 0.95
            assert "language_name" in result
        finally:
            os.unlink(temp_path)

    @patch("app.core.transcribe._get_client")
    def test_transcribe_auto_detect(self, mock_get_client: MagicMock) -> None:
        """Test transcription with auto-detect."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        # Use Urdu script text to ensure text-based detection returns ur-PK
        mock_result = MagicMock()
        mock_alt = MagicMock()
        mock_alt.transcript = "یہ اردو متن ہے جو ٹیسٹ کے لیے استعمال ہو رہا ہے"  # Urdu text
        mock_alt.confidence = 0.88
        mock_alt.language_code = "ur-PK"
        mock_result.alternatives = [mock_alt]

        mock_response = MagicMock()
        mock_response.results = [mock_result]
        mock_client.recognize.return_value = mock_response

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            temp_path = f.name
            with wave.open(temp_path, "w") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(16000)
                wf.writeframes(b"\x00" * 32000)

        try:
            result = transcribe(temp_path, auto_detect=True)

            assert result["transcript"] == "یہ اردو متن ہے جو ٹیسٹ کے لیے استعمال ہو رہا ہے"
            assert result["detected_language"] == "ur-PK"
        finally:
            os.unlink(temp_path)

    @patch("app.core.transcribe._get_client")
    def test_transcribe_text_based_correction(self, mock_get_client: MagicMock) -> None:
        """Test text-based language correction."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        # Simulate acoustic detection of Urdu but English text
        mock_result = MagicMock()
        mock_alt = MagicMock()
        mock_alt.transcript = "This is clearly English text from the transcription"
        mock_alt.confidence = 0.85
        mock_alt.language_code = "ur-PK"  # Wrong acoustic detection
        mock_result.alternatives = [mock_alt]

        mock_response = MagicMock()
        mock_response.results = [mock_result]
        mock_client.recognize.return_value = mock_response

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            temp_path = f.name
            with wave.open(temp_path, "w") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(16000)
                wf.writeframes(b"\x00" * 32000)

        try:
            result = transcribe(temp_path, auto_detect=True)

            # Text-based detection should correct to English
            assert result["detected_language"] == "en-US"
        finally:
            os.unlink(temp_path)
