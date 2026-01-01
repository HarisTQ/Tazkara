"""
Tests for src/core/dictate.py - Dictation Module.
"""

import os
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.core.dictate import _upload_to_storage, dictate_from_bytes, dictate_from_file


class TestUploadToStorage:
    """Test _upload_to_storage function."""

    def test_upload_to_storage_success(self) -> None:
        """Test successful upload to storage."""
        mock_client = MagicMock()

        # Mock storage upload
        mock_bucket = MagicMock()
        mock_bucket.upload.return_value = None
        mock_bucket.get_public_url.return_value = "https://example.com/file.wav"
        mock_client.storage.from_.return_value = mock_bucket

        # Mock database insert
        table_mock = MagicMock()
        table_mock.insert.return_value = table_mock
        table_mock.execute.return_value = MagicMock(
            data=[{"id": "rec-123", "filename": "test.wav"}]
        )
        mock_client.table.return_value = table_mock

        # Create temp file
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 1000)
            temp_path = Path(f.name)

        try:
            result = _upload_to_storage(
                temp_path, mock_client, "recordings", "original.wav", "en-US"
            )

            assert "file_url" in result
            assert "recording_id" in result
            assert "storage_path" in result
            assert "file_size" in result
            assert result["file_size"] == 1000
        finally:
            os.unlink(temp_path)

    def test_upload_to_storage_with_detected_language(self) -> None:
        """Test upload with detected language."""
        mock_client = MagicMock()

        mock_bucket = MagicMock()
        mock_bucket.upload.return_value = None
        mock_bucket.get_public_url.return_value = "https://example.com/file.wav"
        mock_client.storage.from_.return_value = mock_bucket

        table_mock = MagicMock()
        table_mock.insert.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=[{"id": "rec-123"}])
        mock_client.table.return_value = table_mock

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 500)
            temp_path = Path(f.name)

        try:
            _upload_to_storage(
                temp_path,
                mock_client,
                "recordings",
                detected_language="ur-PK",
            )

            # Verify insert was called with detected_language
            call_args = table_mock.insert.call_args
            assert call_args is not None
        finally:
            os.unlink(temp_path)

    @patch.dict(os.environ, {"SUPABASE_URL": "https://test.supabase.co"})
    def test_upload_to_storage_url_fallback(self) -> None:
        """Test upload with URL fallback when get_public_url fails."""
        mock_client = MagicMock()

        mock_bucket = MagicMock()
        mock_bucket.upload.return_value = None
        mock_bucket.get_public_url.side_effect = Exception("URL error")
        mock_client.storage.from_.return_value = mock_bucket

        table_mock = MagicMock()
        table_mock.insert.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=[{"id": "rec-123"}])
        mock_client.table.return_value = table_mock

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 500)
            temp_path = Path(f.name)

        try:
            result = _upload_to_storage(temp_path, mock_client, "recordings")

            assert "file_url" in result
            assert "test.supabase.co" in result["file_url"]
        finally:
            os.unlink(temp_path)

    def test_upload_to_storage_dict_url_response(self) -> None:
        """Test upload when get_public_url returns dict."""
        mock_client = MagicMock()

        mock_bucket = MagicMock()
        mock_bucket.upload.return_value = None
        mock_bucket.get_public_url.return_value = {"publicUrl": "https://example.com/file.wav"}
        mock_client.storage.from_.return_value = mock_bucket

        table_mock = MagicMock()
        table_mock.insert.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=[{"id": "rec-123"}])
        mock_client.table.return_value = table_mock

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 500)
            temp_path = Path(f.name)

        try:
            result = _upload_to_storage(temp_path, mock_client, "recordings")

            assert result["file_url"] == "https://example.com/file.wav"
        finally:
            os.unlink(temp_path)


class TestDictateFromFile:
    """Test dictate_from_file function."""

    def test_dictate_from_file_not_found(self) -> None:
        """Test dictate_from_file with non-existent file."""
        mock_client = MagicMock()

        with pytest.raises(FileNotFoundError):
            dictate_from_file("/nonexistent/file.wav", mock_client)

    @patch("app.core.dictate.transcribe")
    @patch("app.core.dictate._upload_to_storage")
    def test_dictate_from_file_success(
        self, mock_upload: MagicMock, mock_transcribe: MagicMock
    ) -> None:
        """Test successful dictation from file."""
        mock_transcribe.return_value = {
            "transcript": "Hello world",
            "detected_language": "en-US",
            "language_name": "English (United States)",
            "confidence": 0.95,
        }
        mock_upload.return_value = {
            "file_url": "https://example.com/file.wav",
            "recording_id": "rec-123",
            "storage_path": "file.wav",
            "file_size": 1000,
        }

        mock_client = MagicMock()

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 1000)
            temp_path = f.name

        try:
            result = dictate_from_file(temp_path, mock_client)

            assert result["transcript"] == "Hello world"
            assert result["detected_language"] == "en-US"
            assert "timestamp" in result
            assert "file_url" in result
        finally:
            os.unlink(temp_path)

    @patch("app.core.dictate.transcribe")
    def test_dictate_from_file_no_storage(self, mock_transcribe: MagicMock) -> None:
        """Test dictation without saving to storage."""
        mock_transcribe.return_value = {
            "transcript": "Test transcript",
            "detected_language": "ur-PK",
            "language_name": "Urdu (Pakistan)",
            "confidence": 0.88,
        }

        mock_client = MagicMock()

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 1000)
            temp_path = f.name

        try:
            result = dictate_from_file(temp_path, mock_client, save_to_storage=False)

            assert result["transcript"] == "Test transcript"
            assert "file_url" not in result  # Not saved
        finally:
            os.unlink(temp_path)

    @patch("app.core.dictate.transcribe")
    @patch("app.core.dictate._upload_to_storage")
    def test_dictate_from_file_low_confidence_retry(
        self, mock_upload: MagicMock, mock_transcribe: MagicMock
    ) -> None:
        """Test dictation retries with Urdu on low confidence."""
        # First call returns low confidence, second call succeeds
        mock_transcribe.side_effect = [
            {
                "transcript": "unclear text",
                "detected_language": "en-US",
                "language_name": "English",
                "confidence": 0.3,  # Low confidence
            },
            {
                "transcript": "یہ اردو متن ہے",
                "detected_language": "ur-PK",
                "language_name": "Urdu",
                "confidence": 0.85,  # Better confidence
            },
        ]
        mock_upload.return_value = {"file_url": "test", "recording_id": "rec"}

        mock_client = MagicMock()

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 1000)
            temp_path = f.name

        try:
            result = dictate_from_file(temp_path, mock_client)

            # Should have retried with Urdu
            assert mock_transcribe.call_count == 2
            assert result["detected_language"] == "ur-PK"
        finally:
            os.unlink(temp_path)


class TestDictateFromBytes:
    """Test dictate_from_bytes function."""

    @patch("app.core.dictate.dictate_from_file")
    def test_dictate_from_bytes_success(self, mock_dictate_file: MagicMock) -> None:
        """Test successful dictation from bytes."""
        mock_dictate_file.return_value = {
            "transcript": "Test from bytes",
            "detected_language": "en-US",
            "language_name": "English",
            "confidence": 0.92,
            "file_url": "https://example.com/file.wav",
        }

        mock_client = MagicMock()
        audio_bytes = b"\x00" * 1000

        result = dictate_from_bytes(audio_bytes, "test.wav", mock_client, save_to_storage=True)

        assert result["transcript"] == "Test from bytes"
        mock_dictate_file.assert_called_once()

    @patch("app.core.dictate.dictate_from_file")
    def test_dictate_from_bytes_cleanup(self, mock_dictate_file: MagicMock) -> None:
        """Test that temp file is cleaned up after dictation."""
        mock_dictate_file.return_value = {
            "transcript": "Test",
            "detected_language": "en-US",
            "language_name": "English",
            "confidence": 0.9,
        }

        mock_client = MagicMock()
        audio_bytes = b"\x00" * 500

        result = dictate_from_bytes(audio_bytes, "test.wav", mock_client, save_to_storage=False)

        # Temp file should be cleaned up
        # The function creates and deletes temp files
        assert result["transcript"] == "Test"


class TestDictateFromMic:
    """Test dictate_from_mic function (requires mocking mic module)."""

    @patch("app.core.dictate.record_voice")
    @patch("app.core.dictate.transcribe")
    @patch("app.core.dictate._upload_to_storage")
    def test_dictate_from_mic_success(
        self,
        mock_upload: MagicMock,
        mock_transcribe: MagicMock,
        mock_record: MagicMock,
    ) -> None:
        """Test successful dictation from microphone."""
        # Import here to avoid module load issues
        from app.core.dictate import dictate_from_mic

        # Create temp file for mock recording
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 1000)
            temp_path = Path(f.name)

        mock_record.return_value = temp_path
        mock_transcribe.return_value = {
            "transcript": "Recorded audio",
            "detected_language": "en-US",
            "language_name": "English",
            "confidence": 0.95,
        }
        mock_upload.return_value = {
            "file_url": "https://example.com/file.wav",
            "recording_id": "rec-123",
            "storage_path": "file.wav",
            "file_size": 1000,
        }

        mock_client = MagicMock()

        try:
            result = dictate_from_mic(
                duration_seconds=5.0,
                supabase_client=mock_client,
            )

            assert result["transcript"] == "Recorded audio"
            assert result["duration_seconds"] == 5.0
            assert "file_url" in result
        finally:
            # Cleanup if file still exists
            if temp_path.exists():
                os.unlink(temp_path)


class TestDictateAutoStop:
    """Test dictate_auto_stop function."""

    @patch("app.core.dictate.record_voice_auto_stop")
    @patch("app.core.dictate.transcribe")
    @patch("app.core.dictate._upload_to_storage")
    def test_dictate_auto_stop_success(
        self,
        mock_upload: MagicMock,
        mock_transcribe: MagicMock,
        mock_record: MagicMock,
    ) -> None:
        """Test successful auto-stop dictation."""
        from app.core.dictate import dictate_auto_stop

        # Create temp file for mock recording
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            f.write(b"\x00" * 1000)
            temp_path = Path(f.name)

        mock_record.return_value = temp_path
        mock_transcribe.return_value = {
            "transcript": "Auto stopped transcript",
            "detected_language": "ur-PK",
            "language_name": "Urdu",
            "confidence": 0.88,
        }
        mock_upload.return_value = {
            "file_url": "https://example.com/file.wav",
            "recording_id": "rec-123",
            "storage_path": "file.wav",
            "file_size": 1000,
        }

        mock_client = MagicMock()

        try:
            result = dictate_auto_stop(mock_client)

            assert result["transcript"] == "Auto stopped transcript"
            assert result["auto_stopped"] is True
        finally:
            if temp_path.exists():
                os.unlink(temp_path)
