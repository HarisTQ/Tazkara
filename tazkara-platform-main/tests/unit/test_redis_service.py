"""
Tests for Redis service - queue operations and connection management.
"""

import json
from unittest.mock import MagicMock, patch


class TestRedisServiceConnection:
    """Tests for Redis connection management."""

    def test_redis_service_ping_success(self) -> None:
        """Test successful Redis ping."""
        with patch("app.services.redis_service.redis") as mock_redis:
            mock_client = MagicMock()
            mock_client.ping.return_value = True
            mock_redis.Redis.return_value = mock_client
            mock_redis.ConnectionPool.from_url.return_value = MagicMock()

            from app.services.redis_service import RedisService

            service = RedisService()
            service._pool = MagicMock()
            service._client = mock_client

            result = service.ping()
            assert result is True

    def test_redis_service_ping_failure(self) -> None:
        """Test Redis ping failure."""
        import redis as real_redis

        with patch("app.services.redis_service.redis") as mock_redis:
            mock_client = MagicMock()
            mock_client.ping.side_effect = real_redis.ConnectionError("Connection failed")
            mock_redis.ConnectionPool.from_url.return_value = MagicMock()
            # Keep the real ConnectionError so except clause works
            mock_redis.ConnectionError = real_redis.ConnectionError

            from app.services.redis_service import RedisService

            service = RedisService()
            service._pool = MagicMock()
            service._client = mock_client

            result = service.ping()
            assert result is False

    def test_redis_service_health_check_healthy(self) -> None:
        """Test health check returns healthy status."""
        with patch("app.services.redis_service.redis") as mock_redis:
            mock_client = MagicMock()
            mock_client.info.side_effect = [
                {"redis_version": "8.0.0"},
                {"connected_clients": 5},
                {"used_memory_human": "1M"},
            ]
            mock_redis.ConnectionPool.from_url.return_value = MagicMock()

            from app.services.redis_service import RedisService

            service = RedisService()
            service._pool = MagicMock()
            service._client = mock_client

            result = service.health_check()
            assert result["status"] == "healthy"
            assert result["version"] == "8.0.0"

    def test_redis_service_health_check_unhealthy(self) -> None:
        """Test health check returns unhealthy status on error."""
        import redis as real_redis

        with patch("app.services.redis_service.redis") as mock_redis:
            mock_client = MagicMock()
            mock_client.info.side_effect = real_redis.ConnectionError("Connection failed")
            mock_redis.ConnectionPool.from_url.return_value = MagicMock()
            # Keep the real ConnectionError so except clause works
            mock_redis.ConnectionError = real_redis.ConnectionError

            from app.services.redis_service import RedisService

            service = RedisService()
            service._pool = MagicMock()
            service._client = mock_client

            result = service.health_check()
            assert result["status"] == "unhealthy"
            assert "error" in result


class TestRedisServiceQueue:
    """Tests for Redis queue operations."""

    def test_enqueue_success(self) -> None:
        """Test successful job enqueue."""
        with patch("app.services.redis_service.redis") as mock_redis:
            mock_client = MagicMock()
            mock_client.rpush.return_value = 1
            mock_redis.ConnectionPool.from_url.return_value = MagicMock()

            from app.services.redis_service import RedisService

            service = RedisService()
            service._pool = MagicMock()
            service._client = mock_client

            result = service.enqueue("test_queue", {"key": "value"})
            assert result is True
            mock_client.rpush.assert_called_once()

    def test_enqueue_failure(self) -> None:
        """Test job enqueue failure."""
        with patch("app.services.redis_service.redis") as mock_redis:
            mock_client = MagicMock()
            mock_client.rpush.side_effect = Exception("Queue error")
            mock_redis.ConnectionPool.from_url.return_value = MagicMock()

            from app.services.redis_service import RedisService

            service = RedisService()
            service._pool = MagicMock()
            service._client = mock_client

            result = service.enqueue("test_queue", {"key": "value"})
            assert result is False

    def test_dequeue_success(self) -> None:
        """Test successful job dequeue."""
        with patch("app.services.redis_service.redis") as mock_redis:
            mock_client = MagicMock()
            job_data = {"job_id": "123", "chunk_id": "456"}
            mock_client.lpop.return_value = json.dumps(job_data)
            mock_redis.ConnectionPool.from_url.return_value = MagicMock()

            from app.services.redis_service import RedisService

            service = RedisService()
            service._pool = MagicMock()
            service._client = mock_client

            result = service.dequeue("test_queue")
            assert result == job_data

    def test_dequeue_empty_queue(self) -> None:
        """Test dequeue from empty queue."""
        with patch("app.services.redis_service.redis") as mock_redis:
            mock_client = MagicMock()
            mock_client.lpop.return_value = None
            mock_redis.ConnectionPool.from_url.return_value = MagicMock()

            from app.services.redis_service import RedisService

            service = RedisService()
            service._pool = MagicMock()
            service._client = mock_client

            result = service.dequeue("test_queue")
            assert result is None

    def test_dequeue_with_timeout(self) -> None:
        """Test blocking dequeue with timeout."""
        with patch("app.services.redis_service.redis") as mock_redis:
            mock_client = MagicMock()
            job_data = {"job_id": "123"}
            mock_client.blpop.return_value = ("test_queue", json.dumps(job_data))
            mock_redis.ConnectionPool.from_url.return_value = MagicMock()

            from app.services.redis_service import RedisService

            service = RedisService()
            service._pool = MagicMock()
            service._client = mock_client

            result = service.dequeue("test_queue", timeout=5)
            assert result == job_data
            mock_client.blpop.assert_called_with("test_queue", timeout=5)

    def test_peek_queue(self) -> None:
        """Test peeking at queue contents."""
        with patch("app.services.redis_service.redis") as mock_redis:
            mock_client = MagicMock()
            jobs = [
                json.dumps({"job_id": "1"}),
                json.dumps({"job_id": "2"}),
            ]
            mock_client.lrange.return_value = jobs
            mock_redis.ConnectionPool.from_url.return_value = MagicMock()

            from app.services.redis_service import RedisService

            service = RedisService()
            service._pool = MagicMock()
            service._client = mock_client

            result = service.peek("test_queue", count=2)
            assert len(result) == 2
            assert result[0]["job_id"] == "1"
            assert result[1]["job_id"] == "2"

    def test_queue_length(self) -> None:
        """Test getting queue length."""
        with patch("app.services.redis_service.redis") as mock_redis:
            mock_client = MagicMock()
            mock_client.llen.return_value = 5
            mock_redis.ConnectionPool.from_url.return_value = MagicMock()

            from app.services.redis_service import RedisService

            service = RedisService()
            service._pool = MagicMock()
            service._client = mock_client

            result = service.queue_length("test_queue")
            assert result == 5


class TestRedisServiceTranscription:
    """Tests for transcription-specific queue operations."""

    def test_enqueue_transcription_success(self) -> None:
        """Test successful transcription job enqueue."""
        with patch("app.services.redis_service.redis") as mock_redis:
            mock_client = MagicMock()
            mock_client.rpush.return_value = 1
            mock_redis.ConnectionPool.from_url.return_value = MagicMock()

            from app.services.redis_service import RedisService

            service = RedisService()
            service._pool = MagicMock()
            service._client = mock_client

            result = service.enqueue_transcription(
                job_id="job-123",
                chunk_id="chunk-456",
                file_url="https://example.com/audio.m4a",
                provider="openai",
            )
            assert result is True

            # Verify the data structure
            call_args = mock_client.rpush.call_args
            queue_name = call_args[0][0]
            job_data = json.loads(call_args[0][1])

            assert queue_name == "transcription_jobs"
            assert job_data["job_id"] == "job-123"
            assert job_data["chunk_id"] == "chunk-456"
            assert job_data["file_url"] == "https://example.com/audio.m4a"
            assert job_data["provider"] == "openai"

    def test_get_transcription_job(self) -> None:
        """Test getting transcription job from queue."""
        with patch("app.services.redis_service.redis") as mock_redis:
            mock_client = MagicMock()
            job_data = {
                "job_id": "job-123",
                "chunk_id": "chunk-456",
                "file_url": "https://example.com/audio.m4a",
            }
            mock_client.blpop.return_value = ("transcription_jobs", json.dumps(job_data))
            mock_redis.ConnectionPool.from_url.return_value = MagicMock()

            from app.services.redis_service import RedisService

            service = RedisService()
            service._pool = MagicMock()
            service._client = mock_client

            result = service.get_transcription_job(timeout=5)
            assert result == job_data

    def test_get_transcription_queue_stats(self) -> None:
        """Test getting transcription queue statistics."""
        with patch("app.services.redis_service.redis") as mock_redis:
            mock_client = MagicMock()
            mock_client.llen.side_effect = [10, 2]  # pending, dead_letter
            mock_redis.ConnectionPool.from_url.return_value = MagicMock()

            from app.services.redis_service import RedisService

            service = RedisService()
            service._pool = MagicMock()
            service._client = mock_client

            result = service.get_transcription_queue_stats()
            assert result["pending_jobs"] == 10
            assert result["dead_letter_jobs"] == 2

    def test_move_to_dead_letter(self) -> None:
        """Test moving failed job to dead letter queue."""
        with patch("app.services.redis_service.redis") as mock_redis:
            mock_client = MagicMock()
            mock_client.rpush.return_value = 1
            mock_redis.ConnectionPool.from_url.return_value = MagicMock()

            from app.services.redis_service import RedisService

            service = RedisService()
            service._pool = MagicMock()
            service._client = mock_client

            job_data = {"job_id": "123", "chunk_id": "456"}
            result = service.move_to_dead_letter(
                job_data,
                error="Processing failed",
                original_queue="transcription_jobs",
            )
            assert result is True

            # Verify dead letter queue data
            call_args = mock_client.rpush.call_args
            queue_name = call_args[0][0]
            dead_job = json.loads(call_args[0][1])

            assert queue_name == "dead_letter_queue"
            assert dead_job["error"] == "Processing failed"
            assert dead_job["original_queue"] == "transcription_jobs"


class TestRedisServiceKeyValue:
    """Tests for key-value operations."""

    def test_set_value(self) -> None:
        """Test setting a value."""
        with patch("app.services.redis_service.redis") as mock_redis:
            mock_client = MagicMock()
            mock_redis.ConnectionPool.from_url.return_value = MagicMock()

            from app.services.redis_service import RedisService

            service = RedisService()
            service._pool = MagicMock()
            service._client = mock_client

            result = service.set("test_key", {"data": "value"})
            assert result is True
            mock_client.set.assert_called_once()

    def test_set_value_with_ttl(self) -> None:
        """Test setting a value with TTL."""
        with patch("app.services.redis_service.redis") as mock_redis:
            mock_client = MagicMock()
            mock_redis.ConnectionPool.from_url.return_value = MagicMock()

            from app.services.redis_service import RedisService

            service = RedisService()
            service._pool = MagicMock()
            service._client = mock_client

            result = service.set("test_key", {"data": "value"}, ttl=3600)
            assert result is True
            mock_client.setex.assert_called_once()

    def test_get_value(self) -> None:
        """Test getting a value."""
        with patch("app.services.redis_service.redis") as mock_redis:
            mock_client = MagicMock()
            mock_client.get.return_value = json.dumps({"data": "value"})
            mock_redis.ConnectionPool.from_url.return_value = MagicMock()

            from app.services.redis_service import RedisService

            service = RedisService()
            service._pool = MagicMock()
            service._client = mock_client

            result = service.get("test_key")
            assert result == {"data": "value"}

    def test_get_nonexistent_value(self) -> None:
        """Test getting a nonexistent value."""
        with patch("app.services.redis_service.redis") as mock_redis:
            mock_client = MagicMock()
            mock_client.get.return_value = None
            mock_redis.ConnectionPool.from_url.return_value = MagicMock()

            from app.services.redis_service import RedisService

            service = RedisService()
            service._pool = MagicMock()
            service._client = mock_client

            result = service.get("nonexistent_key")
            assert result is None

    def test_delete_keys(self) -> None:
        """Test deleting keys."""
        with patch("app.services.redis_service.redis") as mock_redis:
            mock_client = MagicMock()
            mock_client.delete.return_value = 2
            mock_redis.ConnectionPool.from_url.return_value = MagicMock()

            from app.services.redis_service import RedisService

            service = RedisService()
            service._pool = MagicMock()
            service._client = mock_client

            result = service.delete("key1", "key2")
            assert result == 2


class TestRedisServicePubSub:
    """Tests for pub/sub operations."""

    def test_publish_message(self) -> None:
        """Test publishing a message."""
        with patch("app.services.redis_service.redis") as mock_redis:
            mock_client = MagicMock()
            mock_client.publish.return_value = 3  # 3 subscribers received
            mock_redis.ConnectionPool.from_url.return_value = MagicMock()

            from app.services.redis_service import RedisService

            service = RedisService()
            service._pool = MagicMock()
            service._client = mock_client

            result = service.publish("test_channel", {"event": "update"})
            assert result == 3

    def test_subscribe_to_channel(self) -> None:
        """Test subscribing to a channel."""
        with patch("app.services.redis_service.redis") as mock_redis:
            mock_client = MagicMock()
            mock_pubsub = MagicMock()
            mock_client.pubsub.return_value = mock_pubsub
            mock_redis.ConnectionPool.from_url.return_value = MagicMock()

            from app.services.redis_service import RedisService

            service = RedisService()
            service._pool = MagicMock()
            service._client = mock_client

            result = service.subscribe("channel1", "channel2")
            assert result == mock_pubsub
            mock_pubsub.subscribe.assert_called_with("channel1", "channel2")
