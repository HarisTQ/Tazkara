"""
Redis service for connection management and queue operations.

Provides a centralized Redis client with:
- Connection pooling
- Queue operations (push, pop, peek)
- Pub/Sub support
- Health checks
"""

import json
import logging
from typing import Any, Dict, List, Optional

import redis
from redis import ConnectionPool

from app.core.config import settings

logger = logging.getLogger(__name__)


class RedisService:
    """
    Redis service for managing connections and queue operations.

    Uses connection pooling for better performance.
    Thread-safe for use across multiple requests.
    """

    # Queue names
    TRANSCRIPTION_QUEUE = "transcription_jobs"
    NOTIFICATION_QUEUE = "notification_jobs"
    DEAD_LETTER_QUEUE = "dead_letter_queue"

    def __init__(self) -> None:
        self._pool: Optional[ConnectionPool] = None
        self._client: Optional[redis.Redis] = None  # type: ignore

    @property
    def pool(self) -> ConnectionPool:
        """Get or create connection pool."""
        if self._pool is None:
            self._pool = ConnectionPool.from_url(
                settings.REDIS_URL,
                max_connections=10,
                decode_responses=True,
            )
        return self._pool

    @property
    def client(self) -> redis.Redis:  # type: ignore
        """Get Redis client with connection pooling."""
        if self._client is None:
            self._client = redis.Redis(connection_pool=self.pool)
        return self._client

    # ==================== Health Check ====================

    def ping(self) -> bool:
        """Check Redis connection health."""
        try:
            return bool(self.client.ping())
        except redis.ConnectionError:
            logger.error("Redis connection failed")
            return False

    def health_check(self) -> Dict[str, Any]:
        """Get Redis health status."""
        try:
            info = self.client.info("server")
            return {
                "status": "healthy",
                "version": info.get("redis_version"),
                "connected_clients": self.client.info("clients").get("connected_clients"),
                "used_memory": self.client.info("memory").get("used_memory_human"),
            }
        except redis.ConnectionError as e:
            return {"status": "unhealthy", "error": str(e)}

    # ==================== Queue Operations ====================

    def enqueue(self, queue_name: str, data: Dict[str, Any]) -> bool:
        """
        Add a job to the queue.

        Args:
            queue_name: Name of the queue
            data: Job data (will be JSON serialized)

        Returns:
            True if successful
        """
        try:
            self.client.rpush(queue_name, json.dumps(data))
            logger.debug(f"Enqueued job to {queue_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to enqueue job: {e}")
            return False

    def dequeue(self, queue_name: str, timeout: int = 0) -> Optional[Dict[str, Any]]:
        """
        Remove and return a job from the queue.

        Args:
            queue_name: Name of the queue
            timeout: Blocking timeout in seconds (0 = non-blocking)

        Returns:
            Job data or None if queue is empty
        """
        try:
            if timeout > 0:
                result = self.client.blpop(queue_name, timeout=timeout)
                if result:
                    data: Dict[str, Any] = json.loads(str(result[1]))
                    return data
            else:
                result = self.client.lpop(queue_name)
                if result:
                    data = json.loads(str(result))
                    return dict(data)
            return None
        except Exception as e:
            logger.error(f"Failed to dequeue job: {e}")
            return None

    def peek(self, queue_name: str, count: int = 10) -> List[Dict[str, Any]]:
        """
        View jobs in queue without removing them.

        Args:
            queue_name: Name of the queue
            count: Number of jobs to peek

        Returns:
            List of job data
        """
        try:
            items = self.client.lrange(queue_name, 0, count - 1)
            return [json.loads(item) for item in items]
        except Exception as e:
            logger.error(f"Failed to peek queue: {e}")
            return []

    def queue_length(self, queue_name: str) -> int:
        """Get the number of jobs in a queue."""
        try:
            return int(self.client.llen(queue_name))
        except Exception as e:
            logger.error(f"Failed to get queue length: {e}")
            return 0

    def move_to_dead_letter(
        self,
        job_data: Dict[str, Any],
        error: str,
        original_queue: str,
    ) -> bool:
        """
        Move a failed job to the dead letter queue.

        Args:
            job_data: Original job data
            error: Error message
            original_queue: Name of the original queue

        Returns:
            True if successful
        """
        dead_letter_job = {
            **job_data,
            "error": error,
            "original_queue": original_queue,
        }
        return self.enqueue(self.DEAD_LETTER_QUEUE, dead_letter_job)

    # ==================== Transcription Queue Helpers ====================

    def enqueue_transcription(
        self,
        job_id: str,
        chunk_id: str,
        file_url: str,
        **kwargs: Any,
    ) -> bool:
        """
        Add a transcription job to the queue.

        Args:
            job_id: Unique job identifier
            chunk_id: Audio chunk ID
            file_url: URL to the audio file
            **kwargs: Additional job parameters

        Returns:
            True if successful
        """
        job_data = {
            "job_id": job_id,
            "chunk_id": chunk_id,
            "file_url": file_url,
            **kwargs,
        }
        return self.enqueue(self.TRANSCRIPTION_QUEUE, job_data)

    def get_transcription_job(self, timeout: int = 5) -> Optional[Dict[str, Any]]:
        """
        Get the next transcription job from the queue.

        Args:
            timeout: Blocking timeout in seconds

        Returns:
            Job data or None
        """
        return self.dequeue(self.TRANSCRIPTION_QUEUE, timeout=timeout)

    def get_transcription_queue_stats(self) -> Dict[str, Any]:
        """Get transcription queue statistics."""
        return {
            "pending_jobs": self.queue_length(self.TRANSCRIPTION_QUEUE),
            "dead_letter_jobs": self.queue_length(self.DEAD_LETTER_QUEUE),
        }

    # ==================== Pub/Sub Operations ====================

    def publish(self, channel: str, message: Dict[str, Any]) -> int:
        """
        Publish a message to a channel.

        Args:
            channel: Channel name
            message: Message data

        Returns:
            Number of subscribers that received the message
        """
        try:
            return int(self.client.publish(channel, json.dumps(message)))
        except Exception as e:
            logger.error(f"Failed to publish message: {e}")
            return 0

    def subscribe(self, *channels: str) -> redis.client.PubSub:
        """
        Subscribe to channels.

        Args:
            *channels: Channel names to subscribe to

        Returns:
            PubSub object for listening to messages
        """
        pubsub = self.client.pubsub()
        pubsub.subscribe(*channels)
        return pubsub

    # ==================== Key-Value Operations ====================

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set a key with optional TTL."""
        try:
            if ttl:
                self.client.setex(key, ttl, json.dumps(value))
            else:
                self.client.set(key, json.dumps(value))
            return True
        except Exception as e:
            logger.error(f"Failed to set key: {e}")
            return False

    def get(self, key: str) -> Optional[Any]:
        """Get a value by key."""
        try:
            value = self.client.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.error(f"Failed to get key: {e}")
            return None

    def delete(self, *keys: str) -> int:
        """Delete keys."""
        try:
            return int(self.client.delete(*keys))
        except Exception as e:
            logger.error(f"Failed to delete keys: {e}")
            return 0

    # ==================== Cleanup ====================

    def close(self) -> None:
        """Close Redis connections."""
        if self._client:
            self._client.close()
        if self._pool:
            self._pool.disconnect()


# Singleton instance
redis_service = RedisService()
