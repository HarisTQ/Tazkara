"""
Transcription task handlers for processing audio chunks.

These handlers are called by the Redis worker when transcription jobs
are dequeued from the transcription_jobs queue.
"""

import logging
from typing import Any, Dict

import httpx

from app.core.config import get_supabase_client
from app.workers.utils.retry import retry_with_backoff

logger = logging.getLogger(__name__)


def transcribe_chunk_handler(job_data: Dict[str, Any]) -> bool:
    """
    Process a transcription job for an audio chunk.

    Args:
        job_data: Job data containing:
            - job_id: Unique job identifier
            - chunk_id: Audio chunk ID
            - file_url: URL to the audio file
            - provider: Transcription provider (openai, google, uplift, gemini)
            - created_at: Job creation timestamp

    Returns:
        True if transcription succeeded, False otherwise
    """
    job_id = job_data.get("job_id")
    chunk_id = job_data.get("chunk_id")
    file_url = job_data.get("file_url")
    provider = job_data.get("provider", "openai")  # Default to openai

    if not all([job_id, chunk_id, file_url]):
        logger.error(f"Invalid job data: {job_data}")
        return False

    # Type assertions after validation (mypy)
    chunk_id = str(chunk_id)
    file_url = str(file_url)
    provider = str(provider)

    logger.info(f"Processing transcription job {job_id} for chunk {chunk_id}")

    try:
        # Update chunk status to processing
        update_chunk_status(chunk_id, "processing")

        # Download audio file
        audio_content = download_audio(file_url)
        if not audio_content:
            logger.error(f"Failed to download audio for chunk {chunk_id}")
            update_chunk_status(chunk_id, "failed", error="Download failed")
            return False

        # Transcribe audio using specified provider
        transcript = transcribe_audio(audio_content, chunk_id, provider)
        if transcript is None:
            logger.error(f"Transcription failed for chunk {chunk_id}")
            update_chunk_status(chunk_id, "failed", error="Transcription failed")
            return False

        # Save transcript and update status
        save_chunk_transcript(chunk_id, transcript)
        update_chunk_status(chunk_id, "transcribed")

        logger.info(f"Transcription completed for chunk {chunk_id}")
        return True

    except Exception as e:
        logger.error(f"Transcription error for chunk {chunk_id}: {e}")
        update_chunk_status(chunk_id, "failed", error=str(e))
        return False


@retry_with_backoff(max_retries=3, base_delay=1.0)
def download_audio(file_url: str) -> bytes | None:
    """
    Download audio file from URL.

    Args:
        file_url: URL to the audio file

    Returns:
        Audio content as bytes or None on failure
    """
    try:
        with httpx.Client(timeout=60.0) as client:
            response = client.get(file_url)
            response.raise_for_status()
            return bytes(response.content)
    except Exception as e:
        logger.error(f"Download error: {e}")
        raise


def transcribe_audio(
    audio_content: bytes,
    chunk_id: str,
    provider: str = "openai",
) -> str | None:
    """
    Transcribe audio content using the specified AI provider.

    Args:
        audio_content: Audio file content
        chunk_id: Chunk ID for logging
        provider: Transcription provider (openai, google, uplift, gemini)

    Returns:
        Transcript text or None on failure
    """
    try:
        # Use existing transcription service
        # This integrates with the orchestrator API
        from app.services.transcription_service import transcription_service

        # Transcribe using specified provider
        result = transcription_service.transcribe_from_bytes(
            audio_content,
            provider=provider,
        )

        if result and result.get("text"):
            return str(result["text"])

        return None

    except Exception as e:
        logger.error(f"Transcription error for chunk {chunk_id}: {e}")
        return None


def update_chunk_status(
    chunk_id: str,
    status: str,
    error: str | None = None,
) -> None:
    """
    Update chunk status in database.

    Args:
        chunk_id: Chunk ID
        status: New status (processing, transcribed, failed)
        error: Error message if failed
    """
    try:
        client = get_supabase_client()
        update_data: Dict[str, Any] = {"status": status}
        if error:
            update_data["error"] = error

        client.table("recording_chunks").update(update_data).eq("id", chunk_id).execute()

    except Exception as e:
        logger.error(f"Failed to update chunk status: {e}")


def save_chunk_transcript(chunk_id: str, transcript: str) -> None:
    """
    Save transcript text for a chunk.

    Args:
        chunk_id: Chunk ID
        transcript: Transcript text
    """
    try:
        client = get_supabase_client()
        client.table("recording_chunks").update({"transcript": transcript}).eq(
            "id", chunk_id
        ).execute()

    except Exception as e:
        logger.error(f"Failed to save transcript: {e}")
