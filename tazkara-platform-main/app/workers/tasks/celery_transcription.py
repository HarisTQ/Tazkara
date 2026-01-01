"""
Celery transcription tasks for parallel audio chunk processing.

These tasks run in parallel across multiple Celery workers, enabling
fast transcription of long recordings by processing chunks simultaneously.

Usage:
    from app.workers.tasks.celery_transcription import transcribe_chunk

    # Queue a transcription job
    transcribe_chunk.delay(
        chunk_id="uuid",
        recording_id="uuid",
        session_id="uuid",
        file_url="https://...",
        provider="openai"
    )
"""

import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional

import httpx
import redis

from app.core.config import get_supabase_client, settings
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)

# Redis client for pub/sub
redis_client = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)

# Provider fallback order
PROVIDER_FALLBACK_ORDER = ["openai", "google", "uplift", "gemini"]


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=5,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=45,
)
def transcribe_chunk(
    self: Any,
    chunk_id: str,
    recording_id: str,
    session_id: str,
    file_url: str,
    provider: str = "openai",
    api_key: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Transcribe a single audio chunk.

    This task runs in parallel with other chunk transcriptions.
    On failure, it retries with exponential backoff (5s, 15s, 45s).

    Args:
        chunk_id: Audio chunk UUID
        recording_id: Parent recording UUID
        session_id: Recording session UUID
        file_url: URL to download audio file
        provider: Primary transcription provider
        api_key: User's API key (optional, uses system default if not provided)

    Returns:
        Dict with transcription result
    """
    start_time = datetime.now(timezone.utc)
    logger.info(f"[Chunk {chunk_id}] Starting transcription with {provider}")

    try:
        # 1. Update status to processing
        update_chunk_status(chunk_id, "processing")

        # 2. Download audio from storage
        audio_data = download_audio(file_url)
        if not audio_data:
            raise Exception("Failed to download audio file")

        # 3. Transcribe with fallback (pass user's API key if provided)
        transcription = transcribe_with_fallback(
            audio_data=audio_data,
            primary_provider=provider,
            api_key=api_key,
        )

        if not transcription:
            raise Exception("All transcription providers failed")

        # 4. Save transcription to database
        save_transcription(
            chunk_id=chunk_id,
            transcript=transcription["text"],
            provider=transcription["provider"],
            confidence=transcription.get("confidence", 0.0),
        )

        # 5. Update chunk status
        update_chunk_status(chunk_id, "transcribed")

        # 6. Calculate progress
        progress_info = calculate_progress(recording_id)

        # 7. Publish to Redis pub/sub for SSE streaming
        publish_chunk_result(
            session_id=session_id,
            chunk_id=chunk_id,
            transcript=transcription["text"],
            progress=progress_info,
        )

        # 8. Check if all chunks are done
        if progress_info["pending"] == 0:
            # Trigger transcript assembly
            assemble_transcript.delay(recording_id, session_id)

        # 9. Log metrics
        duration = (datetime.now(timezone.utc) - start_time).total_seconds()
        logger.info(
            f"[Chunk {chunk_id}] Transcribed in {duration:.2f}s "
            f"using {transcription['provider']}"
        )

        return {
            "status": "success",
            "chunk_id": chunk_id,
            "provider": transcription["provider"],
            "duration_seconds": duration,
        }

    except Exception as e:
        logger.error(f"[Chunk {chunk_id}] Transcription failed: {e}")
        update_chunk_status(chunk_id, "failed", error=str(e))

        # Celery will retry automatically due to autoretry_for
        raise


@celery_app.task(bind=True)
def assemble_transcript(
    self: Any,
    recording_id: str,
    session_id: str,
) -> Dict[str, Any]:
    """
    Combine all chunk transcriptions into final transcript.

    Called automatically when all chunks are transcribed.

    Args:
        recording_id: Recording UUID
        session_id: Session UUID for pub/sub

    Returns:
        Dict with full transcript info
    """
    logger.info(f"[Recording {recording_id}] Assembling final transcript")

    try:
        client = get_supabase_client()

        # Get all chunks ordered by chunk_number
        result = (
            client.table("recording_chunks")
            .select("chunk_number, transcript, transcription_provider")
            .eq("recording_id", recording_id)
            .order("chunk_number")
            .execute()
        )

        chunks = result.data or []

        # Combine transcripts
        full_text = " ".join(chunk["transcript"] for chunk in chunks if chunk.get("transcript"))
        word_count = len(full_text.split())

        # Get the provider used (from first chunk that has it)
        used_provider = "openai"  # default
        for chunk in chunks:
            if chunk.get("transcription_provider"):
                used_provider = chunk["transcription_provider"]
                break

        # Update recording with full transcript
        recording_result = (
            client.table("recordings")
            .update(
                {
                    "transcript": full_text,
                    "status": "transcribed",
                    "transcribed_at": datetime.now(timezone.utc).isoformat(),
                }
            )
            .eq("id", recording_id)
            .execute()
        )

        # Update history_log with transcript (if user_id exists)
        recording_data = recording_result.data[0] if recording_result.data else None
        if recording_data and recording_data.get("user_id"):
            user_id = recording_data["user_id"]
            try:
                from app.core.history import create_transcription, update_history_with_transcription

                # Create transcription entry
                transcription = create_transcription(
                    client=client,
                    recording_id=recording_id,
                    user_id=user_id,
                    transcript=full_text,
                    provider=used_provider,
                )

                # Update history with transcript
                update_history_with_transcription(
                    client=client,
                    recording_id=recording_id,
                    user_id=user_id,
                    transcription_id=transcription["id"],
                    full_text=full_text,
                )
                logger.info(f"[Recording {recording_id}] History updated with transcript")
            except Exception as e:
                logger.warning(f"[Recording {recording_id}] Failed to update history: {e}")

        # Publish completion event
        publish_completion(
            session_id=session_id,
            recording_id=recording_id,
            full_text=full_text,
            word_count=word_count,
        )

        logger.info(f"[Recording {recording_id}] Transcript assembled: {word_count} words")

        return {
            "status": "success",
            "recording_id": recording_id,
            "word_count": word_count,
        }

    except Exception as e:
        logger.error(f"[Recording {recording_id}] Assembly failed: {e}")
        raise


def download_audio(file_url: str) -> Optional[bytes]:
    """Download audio file from URL."""
    try:
        with httpx.Client(timeout=60.0) as client:
            response = client.get(file_url)
            response.raise_for_status()
            content: bytes = response.content
            return content
    except Exception as e:
        logger.error(f"Download error: {e}")
        return None


def transcribe_with_fallback(
    audio_data: bytes,
    primary_provider: str,
    api_key: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """
    Transcribe audio with provider fallback.

    Tries primary provider first, then falls back to others in order.

    Args:
        audio_data: Audio file bytes
        primary_provider: First provider to try
        api_key: User's API key (optional, uses system default if not provided)

    Returns:
        Dict with text, provider, and confidence, or None if all fail
    """
    from app.services.ai_provider_service import AIProviderService

    ai_service = AIProviderService()

    # Build provider order: primary first, then others
    providers = [primary_provider] + [p for p in PROVIDER_FALLBACK_ORDER if p != primary_provider]

    for provider in providers:
        try:
            logger.info(f"Trying provider: {provider}")
            result = ai_service.transcribe(
                provider=provider,
                audio_data=audio_data,
                api_key=api_key,  # Pass user's API key
            )
            if result and result.get("text"):
                return result
        except Exception as e:
            logger.warning(f"Provider {provider} failed: {e}")
            continue

    return None


def update_chunk_status(
    chunk_id: str,
    status: str,
    error: Optional[str] = None,
) -> None:
    """Update chunk status in database."""
    try:
        client = get_supabase_client()
        update_data: Dict[str, Any] = {"status": status}
        if error:
            update_data["error"] = error
        if status == "transcribed":
            update_data["transcribed_at"] = datetime.now(timezone.utc).isoformat()

        client.table("recording_chunks").update(update_data).eq("id", chunk_id).execute()
    except Exception as e:
        logger.error(f"Failed to update chunk status: {e}")


def save_transcription(
    chunk_id: str,
    transcript: str,
    provider: str,
    confidence: float,
) -> None:
    """Save transcription result to database."""
    try:
        client = get_supabase_client()
        client.table("recording_chunks").update(
            {
                "transcript": transcript,
                "transcription_provider": provider,
                "transcription_confidence": confidence,
            }
        ).eq("id", chunk_id).execute()
    except Exception as e:
        logger.error(f"Failed to save transcription: {e}")


def calculate_progress(recording_id: str) -> Dict[str, Any]:
    """Calculate transcription progress for a recording."""
    try:
        client = get_supabase_client()
        result = (
            client.table("recording_chunks")
            .select("status")
            .eq("recording_id", recording_id)
            .execute()
        )

        chunks = result.data or []
        total = len(chunks)
        transcribed = sum(1 for c in chunks if c["status"] == "transcribed")
        pending = total - transcribed

        return {
            "total": total,
            "transcribed": transcribed,
            "pending": pending,
            "percentage": int((transcribed / total) * 100) if total > 0 else 0,
        }
    except Exception as e:
        logger.error(f"Failed to calculate progress: {e}")
        return {"total": 0, "transcribed": 0, "pending": 0, "percentage": 0}


def publish_chunk_result(
    session_id: str,
    chunk_id: str,
    transcript: str,
    progress: Dict[str, Any],
) -> None:
    """Publish chunk transcription result to Redis pub/sub."""
    try:
        message = json.dumps(
            {
                "event": "chunk_transcribed",
                "data": {
                    "chunk_id": chunk_id,
                    "transcript": transcript,
                    "progress": progress["percentage"],
                    "transcribed": progress["transcribed"],
                    "total": progress["total"],
                },
            }
        )
        redis_client.publish(f"recording:{session_id}", message)
        logger.debug(f"Published chunk result to recording:{session_id}")
    except Exception as e:
        logger.error(f"Failed to publish chunk result: {e}")


def publish_completion(
    session_id: str,
    recording_id: str,
    full_text: str,
    word_count: int,
) -> None:
    """Publish transcription completion to Redis pub/sub."""
    try:
        message = json.dumps(
            {
                "event": "transcription_complete",
                "data": {
                    "recording_id": recording_id,
                    "transcript": full_text,
                    "word_count": word_count,
                    "status": "transcribed",
                },
            }
        )
        redis_client.publish(f"recording:{session_id}", message)
        logger.info(f"Published completion to recording:{session_id}")
    except Exception as e:
        logger.error(f"Failed to publish completion: {e}")
