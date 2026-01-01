"""
Tests for Celery transcription tasks.

Tests the parallel transcription worker tasks including:
- transcribe_chunk task
- assemble_transcript task
- Helper functions (download_audio, update_chunk_status, etc.)
"""

import json
from typing import Any, Dict
from unittest.mock import MagicMock, patch

import pytest

# Test constants
TEST_CHUNK_ID = "test-chunk-123"
TEST_RECORDING_ID = "test-recording-456"
TEST_SESSION_ID = "test-session-789"
TEST_USER_ID = "test-user-id"
TEST_FILE_URL = "https://test.supabase.co/storage/chunk.wav"


def create_mock_chunk(
    chunk_id: str = TEST_CHUNK_ID,
    chunk_number: int = 1,
    transcript: str = "Hello world",
    provider: str = "openai",
) -> Dict[str, Any]:
    """Create mock chunk data."""
    return {
        "id": chunk_id,
        "chunk_number": chunk_number,
        "transcript": transcript,
        "transcription_provider": provider,
        "status": "transcribed",
    }


class TestDownloadAudio:
    """Tests for download_audio function."""

    def test_download_success(self, mock_env_vars: None) -> None:
        """Test successful audio download."""
        with patch("app.workers.tasks.celery_transcription.httpx.Client") as mock_client_class:
            mock_client = MagicMock()
            mock_response = MagicMock()
            mock_response.content = b"audio_data"
            mock_response.raise_for_status = MagicMock()
            mock_client.get.return_value = mock_response
            mock_client_class.return_value.__enter__.return_value = mock_client

            from app.workers.tasks.celery_transcription import download_audio

            result = download_audio(TEST_FILE_URL)

            assert result == b"audio_data"
            mock_client.get.assert_called_once_with(TEST_FILE_URL)

    def test_download_failure(self, mock_env_vars: None) -> None:
        """Test download failure returns None."""
        with patch("app.workers.tasks.celery_transcription.httpx.Client") as mock_client_class:
            mock_client = MagicMock()
            mock_client.get.side_effect = Exception("Network error")
            mock_client_class.return_value.__enter__.return_value = mock_client

            from app.workers.tasks.celery_transcription import download_audio

            result = download_audio(TEST_FILE_URL)

            assert result is None


class TestUpdateChunkStatus:
    """Tests for update_chunk_status function."""

    def test_update_status_processing(self, mock_env_vars: None) -> None:
        """Test updating chunk status to processing."""
        with patch("app.workers.tasks.celery_transcription.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            table_mock = MagicMock()
            table_mock.update.return_value = table_mock
            table_mock.eq.return_value = table_mock
            table_mock.execute.return_value = MagicMock(data=[])
            mock_client.table.return_value = table_mock

            from app.workers.tasks.celery_transcription import update_chunk_status

            update_chunk_status(TEST_CHUNK_ID, "processing")

            mock_client.table.assert_called_with("recording_chunks")
            table_mock.update.assert_called_once()
            call_args = table_mock.update.call_args[0][0]
            assert call_args["status"] == "processing"

    def test_update_status_transcribed_adds_timestamp(self, mock_env_vars: None) -> None:
        """Test updating to transcribed adds transcribed_at."""
        with patch("app.workers.tasks.celery_transcription.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            table_mock = MagicMock()
            table_mock.update.return_value = table_mock
            table_mock.eq.return_value = table_mock
            table_mock.execute.return_value = MagicMock(data=[])
            mock_client.table.return_value = table_mock

            from app.workers.tasks.celery_transcription import update_chunk_status

            update_chunk_status(TEST_CHUNK_ID, "transcribed")

            call_args = table_mock.update.call_args[0][0]
            assert call_args["status"] == "transcribed"
            assert "transcribed_at" in call_args

    def test_update_status_with_error(self, mock_env_vars: None) -> None:
        """Test updating status with error message."""
        with patch("app.workers.tasks.celery_transcription.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            table_mock = MagicMock()
            table_mock.update.return_value = table_mock
            table_mock.eq.return_value = table_mock
            table_mock.execute.return_value = MagicMock(data=[])
            mock_client.table.return_value = table_mock

            from app.workers.tasks.celery_transcription import update_chunk_status

            update_chunk_status(TEST_CHUNK_ID, "failed", error="Transcription failed")

            call_args = table_mock.update.call_args[0][0]
            assert call_args["status"] == "failed"
            assert call_args["error"] == "Transcription failed"

    def test_update_status_handles_db_error(self, mock_env_vars: None) -> None:
        """Test status update handles database error gracefully."""
        with patch("app.workers.tasks.celery_transcription.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_client.table.side_effect = Exception("DB error")
            mock_get_client.return_value = mock_client

            from app.workers.tasks.celery_transcription import update_chunk_status

            # Should not raise
            update_chunk_status(TEST_CHUNK_ID, "processing")


class TestSaveTranscription:
    """Tests for save_transcription function."""

    def test_save_transcription_success(self, mock_env_vars: None) -> None:
        """Test saving transcription to database."""
        with patch("app.workers.tasks.celery_transcription.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            table_mock = MagicMock()
            table_mock.update.return_value = table_mock
            table_mock.eq.return_value = table_mock
            table_mock.execute.return_value = MagicMock(data=[])
            mock_client.table.return_value = table_mock

            from app.workers.tasks.celery_transcription import save_transcription

            save_transcription(
                chunk_id=TEST_CHUNK_ID,
                transcript="Hello world",
                provider="openai",
                confidence=0.95,
            )

            mock_client.table.assert_called_with("recording_chunks")
            call_args = table_mock.update.call_args[0][0]
            assert call_args["transcript"] == "Hello world"
            assert call_args["transcription_provider"] == "openai"
            assert call_args["transcription_confidence"] == 0.95


class TestCalculateProgress:
    """Tests for calculate_progress function."""

    def test_calculate_progress_partial(self, mock_env_vars: None) -> None:
        """Test progress calculation with partial transcription."""
        with patch("app.workers.tasks.celery_transcription.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            table_mock = MagicMock()
            table_mock.select.return_value = table_mock
            table_mock.eq.return_value = table_mock
            table_mock.execute.return_value = MagicMock(
                data=[
                    {"status": "transcribed"},
                    {"status": "transcribed"},
                    {"status": "processing"},
                    {"status": "queued"},
                ]
            )
            mock_client.table.return_value = table_mock

            from app.workers.tasks.celery_transcription import calculate_progress

            result = calculate_progress(TEST_RECORDING_ID)

            assert result["total"] == 4
            assert result["transcribed"] == 2
            assert result["pending"] == 2
            assert result["percentage"] == 50

    def test_calculate_progress_complete(self, mock_env_vars: None) -> None:
        """Test progress calculation when all transcribed."""
        with patch("app.workers.tasks.celery_transcription.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            table_mock = MagicMock()
            table_mock.select.return_value = table_mock
            table_mock.eq.return_value = table_mock
            table_mock.execute.return_value = MagicMock(
                data=[
                    {"status": "transcribed"},
                    {"status": "transcribed"},
                ]
            )
            mock_client.table.return_value = table_mock

            from app.workers.tasks.celery_transcription import calculate_progress

            result = calculate_progress(TEST_RECORDING_ID)

            assert result["total"] == 2
            assert result["transcribed"] == 2
            assert result["pending"] == 0
            assert result["percentage"] == 100

    def test_calculate_progress_empty(self, mock_env_vars: None) -> None:
        """Test progress calculation with no chunks."""
        with patch("app.workers.tasks.celery_transcription.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            table_mock = MagicMock()
            table_mock.select.return_value = table_mock
            table_mock.eq.return_value = table_mock
            table_mock.execute.return_value = MagicMock(data=[])
            mock_client.table.return_value = table_mock

            from app.workers.tasks.celery_transcription import calculate_progress

            result = calculate_progress(TEST_RECORDING_ID)

            assert result["total"] == 0
            assert result["percentage"] == 0


class TestTranscribeWithFallback:
    """Tests for transcribe_with_fallback function."""

    def test_primary_provider_success(self, mock_env_vars: None) -> None:
        """Test transcription with primary provider succeeds."""
        with patch("app.services.ai_provider_service.AIProviderService") as mock_service_class:
            mock_service = MagicMock()
            mock_service.transcribe.return_value = {
                "text": "Hello world",
                "provider": "openai",
                "confidence": 0.95,
            }
            mock_service_class.return_value = mock_service

            from app.workers.tasks.celery_transcription import transcribe_with_fallback

            result = transcribe_with_fallback(
                audio_data=b"audio",
                primary_provider="openai",
            )

            assert result is not None
            assert result["text"] == "Hello world"
            assert result["provider"] == "openai"

    def test_fallback_to_secondary(self, mock_env_vars: None) -> None:
        """Test fallback when primary fails."""
        with patch("app.services.ai_provider_service.AIProviderService") as mock_service_class:
            mock_service = MagicMock()

            # First call fails, second succeeds
            mock_service.transcribe.side_effect = [
                Exception("OpenAI failed"),
                {"text": "Hello from Google", "provider": "google", "confidence": 0.90},
            ]
            mock_service_class.return_value = mock_service

            from app.workers.tasks.celery_transcription import transcribe_with_fallback

            result = transcribe_with_fallback(
                audio_data=b"audio",
                primary_provider="openai",
            )

            assert result is not None
            assert result["text"] == "Hello from Google"
            assert result["provider"] == "google"

    def test_all_providers_fail(self, mock_env_vars: None) -> None:
        """Test when all providers fail."""
        with patch("app.services.ai_provider_service.AIProviderService") as mock_service_class:
            mock_service = MagicMock()
            mock_service.transcribe.side_effect = Exception("Provider failed")
            mock_service_class.return_value = mock_service

            from app.workers.tasks.celery_transcription import transcribe_with_fallback

            result = transcribe_with_fallback(
                audio_data=b"audio",
                primary_provider="openai",
            )

            assert result is None

    def test_uses_custom_api_key(self, mock_env_vars: None) -> None:
        """Test that custom API key is passed to provider."""
        with patch("app.services.ai_provider_service.AIProviderService") as mock_service_class:
            mock_service = MagicMock()
            mock_service.transcribe.return_value = {
                "text": "Test",
                "provider": "openai",
            }
            mock_service_class.return_value = mock_service

            from app.workers.tasks.celery_transcription import transcribe_with_fallback

            transcribe_with_fallback(
                audio_data=b"audio",
                primary_provider="openai",
                api_key="custom-key-123",
            )

            mock_service.transcribe.assert_called_with(
                provider="openai",
                audio_data=b"audio",
                api_key="custom-key-123",
            )


class TestPublishChunkResult:
    """Tests for publish_chunk_result function."""

    def test_publish_success(self, mock_env_vars: None) -> None:
        """Test publishing chunk result to Redis."""
        with patch("app.workers.tasks.celery_transcription.redis_client") as mock_redis:
            from app.workers.tasks.celery_transcription import publish_chunk_result

            publish_chunk_result(
                session_id=TEST_SESSION_ID,
                chunk_id=TEST_CHUNK_ID,
                transcript="Hello world",
                progress={"percentage": 50, "transcribed": 1, "total": 2},
            )

            mock_redis.publish.assert_called_once()
            call_args = mock_redis.publish.call_args
            assert call_args[0][0] == f"recording:{TEST_SESSION_ID}"

            # Verify message content
            message = json.loads(call_args[0][1])
            assert message["event"] == "chunk_transcribed"
            assert message["data"]["chunk_id"] == TEST_CHUNK_ID
            assert message["data"]["transcript"] == "Hello world"
            assert message["data"]["progress"] == 50


class TestPublishCompletion:
    """Tests for publish_completion function."""

    def test_publish_completion_success(self, mock_env_vars: None) -> None:
        """Test publishing completion event to Redis."""
        with patch("app.workers.tasks.celery_transcription.redis_client") as mock_redis:
            from app.workers.tasks.celery_transcription import publish_completion

            publish_completion(
                session_id=TEST_SESSION_ID,
                recording_id=TEST_RECORDING_ID,
                full_text="Complete transcript",
                word_count=2,
            )

            mock_redis.publish.assert_called_once()
            call_args = mock_redis.publish.call_args

            message = json.loads(call_args[0][1])
            assert message["event"] == "transcription_complete"
            assert message["data"]["recording_id"] == TEST_RECORDING_ID
            assert message["data"]["transcript"] == "Complete transcript"
            assert message["data"]["word_count"] == 2


class TestTranscribeChunkTask:
    """Tests for transcribe_chunk Celery task."""

    def test_transcribe_chunk_success(self, mock_env_vars: None) -> None:
        """Test successful chunk transcription."""
        base = "app.workers.tasks.celery_transcription"
        with patch(f"{base}.update_chunk_status") as mock_update, patch(
            f"{base}.download_audio"
        ) as mock_download, patch(f"{base}.transcribe_with_fallback") as mock_transcribe, patch(
            f"{base}.save_transcription"
        ) as mock_save, patch(
            f"{base}.calculate_progress"
        ) as mock_progress, patch(
            f"{base}.publish_chunk_result"
        ) as mock_publish, patch(
            f"{base}.assemble_transcript"
        ) as mock_assemble:
            mock_download.return_value = b"audio_data"
            mock_transcribe.return_value = {
                "text": "Hello world",
                "provider": "openai",
                "confidence": 0.95,
            }
            mock_progress.return_value = {
                "total": 2,
                "transcribed": 1,
                "pending": 1,
                "percentage": 50,
            }

            from app.workers.tasks.celery_transcription import transcribe_chunk

            # Call the task directly using .run() to bypass Celery
            result = transcribe_chunk.run(
                chunk_id=TEST_CHUNK_ID,
                recording_id=TEST_RECORDING_ID,
                session_id=TEST_SESSION_ID,
                file_url=TEST_FILE_URL,
                provider="openai",
            )

            assert result["status"] == "success"
            assert result["chunk_id"] == TEST_CHUNK_ID
            assert result["provider"] == "openai"

            mock_update.assert_any_call(TEST_CHUNK_ID, "processing")
            mock_update.assert_any_call(TEST_CHUNK_ID, "transcribed")
            mock_download.assert_called_once_with(TEST_FILE_URL)
            mock_save.assert_called_once()
            mock_publish.assert_called_once()
            # assemble_transcript should NOT be called since pending > 0
            mock_assemble.delay.assert_not_called()

    def test_transcribe_chunk_triggers_assembly_when_complete(self, mock_env_vars: None) -> None:
        """Test that assembly is triggered when all chunks are done."""
        base = "app.workers.tasks.celery_transcription"
        with patch(f"{base}.update_chunk_status"), patch(
            f"{base}.download_audio"
        ) as mock_download, patch(f"{base}.transcribe_with_fallback") as mock_transcribe, patch(
            f"{base}.save_transcription"
        ), patch(
            f"{base}.calculate_progress"
        ) as mock_progress, patch(
            f"{base}.publish_chunk_result"
        ), patch(
            f"{base}.assemble_transcript"
        ) as mock_assemble:
            mock_download.return_value = b"audio_data"
            mock_transcribe.return_value = {"text": "Hello", "provider": "openai"}
            mock_progress.return_value = {
                "total": 2,
                "transcribed": 2,
                "pending": 0,  # All done!
                "percentage": 100,
            }

            from app.workers.tasks.celery_transcription import transcribe_chunk

            transcribe_chunk.run(
                chunk_id=TEST_CHUNK_ID,
                recording_id=TEST_RECORDING_ID,
                session_id=TEST_SESSION_ID,
                file_url=TEST_FILE_URL,
            )

            # Assembly should be triggered
            mock_assemble.delay.assert_called_once_with(TEST_RECORDING_ID, TEST_SESSION_ID)

    def test_transcribe_chunk_download_failure(self, mock_env_vars: None) -> None:
        """Test chunk transcription when download fails."""
        base = "app.workers.tasks.celery_transcription"
        with patch(f"{base}.update_chunk_status") as mock_update, patch(
            f"{base}.download_audio"
        ) as mock_download:
            mock_download.return_value = None  # Download failed

            from app.workers.tasks.celery_transcription import transcribe_chunk

            with pytest.raises(Exception, match="Failed to download"):
                transcribe_chunk.run(
                    chunk_id=TEST_CHUNK_ID,
                    recording_id=TEST_RECORDING_ID,
                    session_id=TEST_SESSION_ID,
                    file_url=TEST_FILE_URL,
                )

            mock_update.assert_any_call(
                TEST_CHUNK_ID, "failed", error="Failed to download audio file"
            )


class TestAssembleTranscriptTask:
    """Tests for assemble_transcript Celery task."""

    def test_assemble_transcript_success(self, mock_env_vars: None) -> None:
        """Test successful transcript assembly."""
        base = "app.workers.tasks.celery_transcription"
        with patch(f"{base}.get_supabase_client") as mock_get_client, patch(
            f"{base}.publish_completion"
        ) as mock_publish:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            # Mock chunks query
            chunks_mock = MagicMock()
            chunks_mock.select.return_value = chunks_mock
            chunks_mock.eq.return_value = chunks_mock
            chunks_mock.order.return_value = chunks_mock
            chunks_mock.execute.return_value = MagicMock(
                data=[
                    create_mock_chunk(chunk_number=1, transcript="Hello"),
                    create_mock_chunk(chunk_number=2, transcript="world"),
                ]
            )

            # Mock recording update
            update_mock = MagicMock()
            update_mock.update.return_value = update_mock
            update_mock.eq.return_value = update_mock
            update_mock.execute.return_value = MagicMock(
                data=[{"id": TEST_RECORDING_ID, "user_id": None}]  # No user
            )

            def table_selector(name: str) -> MagicMock:
                return chunks_mock if name == "recording_chunks" else update_mock

            mock_client.table.side_effect = table_selector

            from app.workers.tasks.celery_transcription import assemble_transcript

            result = assemble_transcript.run(TEST_RECORDING_ID, TEST_SESSION_ID)

            assert result["status"] == "success"
            assert result["recording_id"] == TEST_RECORDING_ID
            assert result["word_count"] == 2  # "Hello world"

            mock_publish.assert_called_once()

    def test_assemble_transcript_updates_history(self, mock_env_vars: None) -> None:
        """Test that assembly updates history for authenticated users."""
        base = "app.workers.tasks.celery_transcription"
        with patch(f"{base}.get_supabase_client") as mock_get_client, patch(
            f"{base}.publish_completion"
        ), patch("app.core.history.create_transcription") as mock_create_trans, patch(
            "app.core.history.update_history_with_transcription"
        ) as mock_update_history:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            # Mock chunks query
            chunks_mock = MagicMock()
            chunks_mock.select.return_value = chunks_mock
            chunks_mock.eq.return_value = chunks_mock
            chunks_mock.order.return_value = chunks_mock
            chunks_mock.execute.return_value = MagicMock(
                data=[create_mock_chunk(transcript="Test transcript")]
            )

            # Mock recording update - WITH user_id
            update_mock = MagicMock()
            update_mock.update.return_value = update_mock
            update_mock.eq.return_value = update_mock
            update_mock.execute.return_value = MagicMock(
                data=[{"id": TEST_RECORDING_ID, "user_id": TEST_USER_ID}]
            )

            def table_selector(name: str) -> MagicMock:
                return chunks_mock if name == "recording_chunks" else update_mock

            mock_client.table.side_effect = table_selector

            mock_create_trans.return_value = {"id": "trans-123"}

            from app.workers.tasks.celery_transcription import assemble_transcript

            assemble_transcript.run(TEST_RECORDING_ID, TEST_SESSION_ID)

            # History should be updated
            mock_create_trans.assert_called_once()
            mock_update_history.assert_called_once()

    def test_assemble_transcript_gets_provider_from_chunks(self, mock_env_vars: None) -> None:
        """Test that assembly uses provider from chunks."""
        base = "app.workers.tasks.celery_transcription"
        with patch(f"{base}.get_supabase_client") as mock_get_client, patch(
            f"{base}.publish_completion"
        ), patch("app.core.history.create_transcription") as mock_create_trans, patch(
            "app.core.history.update_history_with_transcription"
        ):
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            chunks_mock = MagicMock()
            chunks_mock.select.return_value = chunks_mock
            chunks_mock.eq.return_value = chunks_mock
            chunks_mock.order.return_value = chunks_mock
            chunks_mock.execute.return_value = MagicMock(
                data=[create_mock_chunk(transcript="Test", provider="google")]
            )

            update_mock = MagicMock()
            update_mock.update.return_value = update_mock
            update_mock.eq.return_value = update_mock
            update_mock.execute.return_value = MagicMock(
                data=[{"id": TEST_RECORDING_ID, "user_id": TEST_USER_ID}]
            )

            def table_selector(name: str) -> MagicMock:
                return chunks_mock if name == "recording_chunks" else update_mock

            mock_client.table.side_effect = table_selector

            mock_create_trans.return_value = {"id": "trans-123"}

            from app.workers.tasks.celery_transcription import assemble_transcript

            assemble_transcript.run(TEST_RECORDING_ID, TEST_SESSION_ID)

            # Should use "google" as provider from chunk
            call_kwargs = mock_create_trans.call_args[1]
            assert call_kwargs["provider"] == "google"

    def test_assemble_transcript_empty_chunks(self, mock_env_vars: None) -> None:
        """Test assembly with no chunks."""
        base = "app.workers.tasks.celery_transcription"
        with patch(f"{base}.get_supabase_client") as mock_get_client, patch(
            f"{base}.publish_completion"
        ) as mock_publish:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            chunks_mock = MagicMock()
            chunks_mock.select.return_value = chunks_mock
            chunks_mock.eq.return_value = chunks_mock
            chunks_mock.order.return_value = chunks_mock
            chunks_mock.execute.return_value = MagicMock(data=[])

            update_mock = MagicMock()
            update_mock.update.return_value = update_mock
            update_mock.eq.return_value = update_mock
            update_mock.execute.return_value = MagicMock(data=[{"id": TEST_RECORDING_ID}])

            def table_selector(name: str) -> MagicMock:
                return chunks_mock if name == "recording_chunks" else update_mock

            mock_client.table.side_effect = table_selector

            from app.workers.tasks.celery_transcription import assemble_transcript

            result = assemble_transcript.run(TEST_RECORDING_ID, TEST_SESSION_ID)

            assert result["word_count"] == 0
            mock_publish.assert_called_once()
