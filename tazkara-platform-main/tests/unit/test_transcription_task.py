"""
Tests for transcription task handlers.
"""

from unittest.mock import MagicMock, patch

import pytest


class TestTranscribeChunkHandler:
    """Tests for the main transcription handler."""

    def test_handler_success(self) -> None:
        """Test successful transcription processing."""
        with patch("app.workers.tasks.transcription.update_chunk_status") as mock_update, patch(
            "app.workers.tasks.transcription.download_audio"
        ) as mock_download, patch(
            "app.workers.tasks.transcription.transcribe_audio"
        ) as mock_transcribe, patch(
            "app.workers.tasks.transcription.save_chunk_transcript"
        ) as mock_save:
            mock_download.return_value = b"audio_content"
            mock_transcribe.return_value = "Hello, world!"

            from app.workers.tasks.transcription import transcribe_chunk_handler

            job_data = {
                "job_id": "job-123",
                "chunk_id": "chunk-456",
                "file_url": "https://example.com/audio.m4a",
                "provider": "openai",
            }

            result = transcribe_chunk_handler(job_data)

            assert result is True
            mock_update.assert_any_call("chunk-456", "processing")
            mock_update.assert_any_call("chunk-456", "transcribed")
            mock_download.assert_called_once_with("https://example.com/audio.m4a")
            mock_transcribe.assert_called_once_with(b"audio_content", "chunk-456", "openai")
            mock_save.assert_called_once_with("chunk-456", "Hello, world!")

    def test_handler_invalid_job_data_missing_job_id(self) -> None:
        """Test handler with missing job_id."""
        from app.workers.tasks.transcription import transcribe_chunk_handler

        job_data = {
            "chunk_id": "chunk-456",
            "file_url": "https://example.com/audio.m4a",
        }

        result = transcribe_chunk_handler(job_data)
        assert result is False

    def test_handler_invalid_job_data_missing_chunk_id(self) -> None:
        """Test handler with missing chunk_id."""
        from app.workers.tasks.transcription import transcribe_chunk_handler

        job_data = {
            "job_id": "job-123",
            "file_url": "https://example.com/audio.m4a",
        }

        result = transcribe_chunk_handler(job_data)
        assert result is False

    def test_handler_invalid_job_data_missing_file_url(self) -> None:
        """Test handler with missing file_url."""
        from app.workers.tasks.transcription import transcribe_chunk_handler

        job_data = {
            "job_id": "job-123",
            "chunk_id": "chunk-456",
        }

        result = transcribe_chunk_handler(job_data)
        assert result is False

    def test_handler_download_failure(self) -> None:
        """Test handler when audio download fails."""
        with patch("app.workers.tasks.transcription.update_chunk_status") as mock_update, patch(
            "app.workers.tasks.transcription.download_audio"
        ) as mock_download:
            mock_download.return_value = None

            from app.workers.tasks.transcription import transcribe_chunk_handler

            job_data = {
                "job_id": "job-123",
                "chunk_id": "chunk-456",
                "file_url": "https://example.com/audio.m4a",
            }

            result = transcribe_chunk_handler(job_data)

            assert result is False
            mock_update.assert_any_call("chunk-456", "processing")
            mock_update.assert_any_call("chunk-456", "failed", error="Download failed")

    def test_handler_transcription_failure(self) -> None:
        """Test handler when transcription fails."""
        with patch("app.workers.tasks.transcription.update_chunk_status") as mock_update, patch(
            "app.workers.tasks.transcription.download_audio"
        ) as mock_download, patch(
            "app.workers.tasks.transcription.transcribe_audio"
        ) as mock_transcribe:
            mock_download.return_value = b"audio_content"
            mock_transcribe.return_value = None

            from app.workers.tasks.transcription import transcribe_chunk_handler

            job_data = {
                "job_id": "job-123",
                "chunk_id": "chunk-456",
                "file_url": "https://example.com/audio.m4a",
            }

            result = transcribe_chunk_handler(job_data)

            assert result is False
            mock_update.assert_any_call("chunk-456", "failed", error="Transcription failed")

    def test_handler_exception(self) -> None:
        """Test handler when exception occurs."""
        with patch("app.workers.tasks.transcription.update_chunk_status") as mock_update, patch(
            "app.workers.tasks.transcription.download_audio"
        ) as mock_download:
            mock_download.side_effect = Exception("Network error")

            from app.workers.tasks.transcription import transcribe_chunk_handler

            job_data = {
                "job_id": "job-123",
                "chunk_id": "chunk-456",
                "file_url": "https://example.com/audio.m4a",
            }

            result = transcribe_chunk_handler(job_data)

            assert result is False
            mock_update.assert_any_call("chunk-456", "failed", error="Network error")

    def test_handler_default_provider(self) -> None:
        """Test handler uses default provider when not specified."""
        with patch("app.workers.tasks.transcription.update_chunk_status"), patch(
            "app.workers.tasks.transcription.download_audio"
        ) as mock_download, patch(
            "app.workers.tasks.transcription.transcribe_audio"
        ) as mock_transcribe, patch(
            "app.workers.tasks.transcription.save_chunk_transcript"
        ):
            mock_download.return_value = b"audio_content"
            mock_transcribe.return_value = "Hello!"

            from app.workers.tasks.transcription import transcribe_chunk_handler

            job_data = {
                "job_id": "job-123",
                "chunk_id": "chunk-456",
                "file_url": "https://example.com/audio.m4a",
                # No provider specified
            }

            result = transcribe_chunk_handler(job_data)

            assert result is True
            # Should default to openai
            mock_transcribe.assert_called_once_with(b"audio_content", "chunk-456", "openai")


class TestDownloadAudio:
    """Tests for audio download function."""

    def test_download_success(self) -> None:
        """Test successful audio download."""
        with patch("app.workers.tasks.transcription.httpx.Client") as mock_client_class:
            mock_client = MagicMock()
            mock_response = MagicMock()
            mock_response.content = b"audio_data"
            mock_client.get.return_value = mock_response
            mock_client_class.return_value.__enter__.return_value = mock_client

            from app.workers.tasks.transcription import download_audio

            result = download_audio("https://example.com/audio.m4a")

            assert result == b"audio_data"
            mock_client.get.assert_called_once_with("https://example.com/audio.m4a")

    def test_download_http_error(self) -> None:
        """Test download with HTTP error."""
        with patch("app.workers.tasks.transcription.httpx.Client") as mock_client_class:
            import httpx

            mock_client = MagicMock()
            mock_client.get.side_effect = httpx.HTTPStatusError(
                "404 Not Found",
                request=MagicMock(),
                response=MagicMock(status_code=404),
            )
            mock_client_class.return_value.__enter__.return_value = mock_client

            from app.workers.tasks.transcription import download_audio

            with pytest.raises(httpx.HTTPStatusError):
                download_audio("https://example.com/notfound.m4a")

    def test_download_network_error(self) -> None:
        """Test download with network error."""
        with patch("app.workers.tasks.transcription.httpx.Client") as mock_client_class:
            import httpx

            mock_client = MagicMock()
            mock_client.get.side_effect = httpx.ConnectError("Connection refused")
            mock_client_class.return_value.__enter__.return_value = mock_client

            from app.workers.tasks.transcription import download_audio

            with pytest.raises(httpx.ConnectError):
                download_audio("https://example.com/audio.m4a")


class TestTranscribeAudio:
    """Tests for audio transcription function."""

    def test_transcribe_success(self) -> None:
        """Test successful transcription."""
        with patch("app.services.transcription_service.transcription_service") as mock_service:
            mock_service.transcribe_from_bytes.return_value = {"text": "Hello, world!"}

            from app.workers.tasks.transcription import transcribe_audio

            result = transcribe_audio(b"audio_content", "chunk-123", "openai")

            assert result == "Hello, world!"
            mock_service.transcribe_from_bytes.assert_called_once_with(
                b"audio_content", provider="openai"
            )

    def test_transcribe_with_different_providers(self) -> None:
        """Test transcription with different providers."""
        providers = ["openai", "google", "uplift", "gemini"]

        for provider in providers:
            with patch("app.services.transcription_service.transcription_service") as mock_service:
                mock_service.transcribe_from_bytes.return_value = {"text": f"Text from {provider}"}

                from app.workers.tasks.transcription import transcribe_audio

                result = transcribe_audio(b"audio_content", "chunk-123", provider)

                assert result == f"Text from {provider}"
                mock_service.transcribe_from_bytes.assert_called_once_with(
                    b"audio_content", provider=provider
                )

    def test_transcribe_empty_result(self) -> None:
        """Test transcription with empty result."""
        with patch("app.services.transcription_service.transcription_service") as mock_service:
            mock_service.transcribe_from_bytes.return_value = {"text": ""}

            from app.workers.tasks.transcription import transcribe_audio

            result = transcribe_audio(b"audio_content", "chunk-123", "openai")

            assert result is None

    def test_transcribe_no_text_key(self) -> None:
        """Test transcription when result has no text key."""
        with patch("app.services.transcription_service.transcription_service") as mock_service:
            mock_service.transcribe_from_bytes.return_value = {"error": "Something went wrong"}

            from app.workers.tasks.transcription import transcribe_audio

            result = transcribe_audio(b"audio_content", "chunk-123", "openai")

            assert result is None

    def test_transcribe_none_result(self) -> None:
        """Test transcription when service returns None."""
        with patch("app.services.transcription_service.transcription_service") as mock_service:
            mock_service.transcribe_from_bytes.return_value = None

            from app.workers.tasks.transcription import transcribe_audio

            result = transcribe_audio(b"audio_content", "chunk-123", "openai")

            assert result is None

    def test_transcribe_service_exception(self) -> None:
        """Test transcription when service raises exception."""
        with patch("app.services.transcription_service.transcription_service") as mock_service:
            mock_service.transcribe_from_bytes.side_effect = Exception("Service error")

            from app.workers.tasks.transcription import transcribe_audio

            result = transcribe_audio(b"audio_content", "chunk-123", "openai")

            assert result is None


class TestUpdateChunkStatus:
    """Tests for chunk status update function."""

    def test_update_status_success(self) -> None:
        """Test successful status update."""
        with patch("app.workers.tasks.transcription.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            from app.workers.tasks.transcription import update_chunk_status

            update_chunk_status("chunk-123", "processing")

            mock_client.table.assert_called_with("recording_chunks")
            mock_client.table().update.assert_called_with({"status": "processing"})

    def test_update_status_with_error(self) -> None:
        """Test status update with error message."""
        with patch("app.workers.tasks.transcription.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            from app.workers.tasks.transcription import update_chunk_status

            update_chunk_status("chunk-123", "failed", error="Download failed")

            mock_client.table.assert_called_with("recording_chunks")
            mock_client.table().update.assert_called_with(
                {
                    "status": "failed",
                    "error": "Download failed",
                }
            )

    def test_update_status_database_error(self) -> None:
        """Test status update handles database error gracefully."""
        with patch("app.workers.tasks.transcription.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_client.table.side_effect = Exception("Database error")
            mock_get_client.return_value = mock_client

            from app.workers.tasks.transcription import update_chunk_status

            # Should not raise, just log error
            update_chunk_status("chunk-123", "processing")


class TestSaveChunkTranscript:
    """Tests for saving chunk transcript."""

    def test_save_transcript_success(self) -> None:
        """Test successful transcript save."""
        with patch("app.workers.tasks.transcription.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            from app.workers.tasks.transcription import save_chunk_transcript

            save_chunk_transcript("chunk-123", "Hello, world!")

            mock_client.table.assert_called_with("recording_chunks")
            mock_client.table().update.assert_called_with({"transcript": "Hello, world!"})

    def test_save_transcript_database_error(self) -> None:
        """Test transcript save handles database error gracefully."""
        with patch("app.workers.tasks.transcription.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_client.table.side_effect = Exception("Database error")
            mock_get_client.return_value = mock_client

            from app.workers.tasks.transcription import save_chunk_transcript

            # Should not raise, just log error
            save_chunk_transcript("chunk-123", "Hello, world!")

    def test_save_empty_transcript(self) -> None:
        """Test saving empty transcript."""
        with patch("app.workers.tasks.transcription.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            from app.workers.tasks.transcription import save_chunk_transcript

            save_chunk_transcript("chunk-123", "")

            mock_client.table.assert_called_with("recording_chunks")
            mock_client.table().update.assert_called_with({"transcript": ""})

    def test_save_long_transcript(self) -> None:
        """Test saving long transcript."""
        with patch("app.workers.tasks.transcription.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            from app.workers.tasks.transcription import save_chunk_transcript

            long_text = "A" * 10000  # Very long transcript
            save_chunk_transcript("chunk-123", long_text)

            mock_client.table.assert_called_with("recording_chunks")
            mock_client.table().update.assert_called_with({"transcript": long_text})
