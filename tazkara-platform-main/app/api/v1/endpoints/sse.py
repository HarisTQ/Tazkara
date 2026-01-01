"""
Server-Sent Events (SSE) endpoint for real-time transcription streaming.

This endpoint allows frontend clients to receive real-time updates
as chunks are transcribed by the Celery workers.

Usage:
    // JavaScript
    const eventSource = new EventSource('/sse/transcription/{session_id}');
    eventSource.onmessage = (event) => {
        const data = JSON.parse(event.data);
        console.log('Chunk transcribed:', data);
    };
"""

import asyncio
import json
import logging
from typing import AsyncGenerator

import redis.asyncio as aioredis
from fastapi import APIRouter, HTTPException
from sse_starlette.sse import EventSourceResponse

from app.core.config import settings

logger = logging.getLogger(__name__)
router = APIRouter()


async def transcription_event_generator(
    session_id: str,
) -> AsyncGenerator[dict, None]:
    """
    Generate SSE events from Redis pub/sub for a recording session.

    Args:
        session_id: Recording session UUID

    Yields:
        Dict with event data for SSE
    """
    channel_name = f"recording:{session_id}"

    try:
        # Connect to Redis
        redis_client = aioredis.from_url(
            settings.REDIS_URL,
            decode_responses=True,
        )
        pubsub = redis_client.pubsub()

        # Subscribe to session channel
        await pubsub.subscribe(channel_name)
        logger.info(f"SSE subscribed to {channel_name}")

        # Send initial connection event
        yield {
            "event": "connected",
            "data": json.dumps(
                {
                    "session_id": session_id,
                    "status": "listening",
                }
            ),
        }

        # Listen for messages
        async for message in pubsub.listen():
            if message["type"] == "message":
                try:
                    data = json.loads(message["data"])
                    event_type = data.get("event", "update")
                    event_data = data.get("data", data)

                    yield {
                        "event": event_type,
                        "data": json.dumps(event_data),
                    }

                    # If transcription is complete, close the connection
                    if event_type == "transcription_complete":
                        logger.info(f"Transcription complete for {session_id}")
                        break

                except json.JSONDecodeError as e:
                    logger.error(f"Invalid JSON in message: {e}")
                    continue

    except asyncio.CancelledError:
        logger.info(f"SSE connection cancelled for {session_id}")
        raise
    except Exception as e:
        logger.error(f"SSE error for {session_id}: {e}")
        yield {
            "event": "error",
            "data": json.dumps({"error": str(e)}),
        }
    finally:
        # Cleanup
        try:
            await pubsub.unsubscribe(channel_name)
            await redis_client.close()
        except Exception as e:
            logger.debug(f"Error during SSE cleanup: {e}")


@router.get("/transcription/{session_id}")
async def stream_transcription(session_id: str) -> EventSourceResponse:
    """
    Stream transcription progress for a recording session.

    This endpoint uses Server-Sent Events (SSE) to push real-time
    updates to the client as audio chunks are transcribed.

    Events:
    - connected: Initial connection established
    - chunk_transcribed: A chunk was transcribed (includes progress %)
    - transcription_complete: All chunks transcribed (includes full text)
    - error: An error occurred

    Args:
        session_id: Recording session UUID

    Returns:
        EventSourceResponse with transcription updates

    Example:
        ```javascript
        const es = new EventSource('/sse/transcription/abc-123');

        es.addEventListener('chunk_transcribed', (e) => {
            const data = JSON.parse(e.data);
            console.log(`Progress: ${data.progress}%`);
            console.log(`Chunk text: ${data.transcript}`);
        });

        es.addEventListener('transcription_complete', (e) => {
            const data = JSON.parse(e.data);
            console.log('Full transcript:', data.transcript);
            es.close();
        });

        es.addEventListener('error', (e) => {
            console.error('SSE error:', e);
            es.close();
        });
        ```
    """
    if not session_id:
        raise HTTPException(status_code=400, detail="session_id is required")

    return EventSourceResponse(
        transcription_event_generator(session_id),
        media_type="text/event-stream",
    )


@router.get("/health")
async def sse_health():
    """
    Check SSE service health.

    Returns:
        Dict with health status
    """
    try:
        redis_client = aioredis.from_url(settings.REDIS_URL)
        await redis_client.ping()
        await redis_client.close()

        return {
            "status": "healthy",
            "service": "sse",
            "redis": "connected",
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "service": "sse",
            "error": str(e),
        }
