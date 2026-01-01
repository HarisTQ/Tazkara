"""
Tests for Redis background worker.
"""

from typing import Any, Dict
from unittest.mock import patch

import pytest


class TestRedisWorkerRegistration:
    """Tests for worker handler registration."""

    def test_register_handler(self) -> None:
        """Test registering a job handler."""
        from app.workers.redis_worker import RedisWorker

        worker = RedisWorker()

        def test_handler(job_data: Dict[str, Any]) -> bool:
            return True

        worker.register_handler("test_queue", test_handler)

        assert "test_queue" in worker.handlers
        assert worker.handlers["test_queue"] == test_handler

    def test_register_multiple_handlers(self) -> None:
        """Test registering multiple handlers."""
        from app.workers.redis_worker import RedisWorker

        worker = RedisWorker()

        def handler1(job_data: Dict[str, Any]) -> bool:
            return True

        def handler2(job_data: Dict[str, Any]) -> bool:
            return True

        worker.register_handler("queue1", handler1)
        worker.register_handler("queue2", handler2)

        assert len(worker.handlers) == 2
        assert "queue1" in worker.handlers
        assert "queue2" in worker.handlers


class TestRedisWorkerJobProcessing:
    """Tests for job processing."""

    def test_process_job_success(self) -> None:
        """Test successful job processing."""
        from app.workers.redis_worker import RedisWorker

        worker = RedisWorker()

        processed_jobs = []

        def test_handler(job_data: Dict[str, Any]) -> bool:
            processed_jobs.append(job_data)
            return True

        worker.register_handler("test_queue", test_handler)

        job_data = {"job_id": "123", "data": "test"}
        result = worker.process_job("test_queue", job_data)

        assert result is True
        assert len(processed_jobs) == 1
        assert processed_jobs[0] == job_data

    def test_process_job_handler_returns_false(self) -> None:
        """Test job processing when handler returns False."""
        with patch("app.workers.redis_worker.redis_service") as mock_redis:
            from app.workers.redis_worker import RedisWorker

            worker = RedisWorker()

            def failing_handler(job_data: Dict[str, Any]) -> bool:
                return False

            worker.register_handler("test_queue", failing_handler)

            job_data = {"job_id": "123"}
            result = worker.process_job("test_queue", job_data)

            assert result is False
            mock_redis.move_to_dead_letter.assert_called_once()

    def test_process_job_handler_raises_exception(self) -> None:
        """Test job processing when handler raises exception."""
        with patch("app.workers.redis_worker.redis_service") as mock_redis:
            from app.workers.redis_worker import RedisWorker

            worker = RedisWorker()

            def error_handler(job_data: Dict[str, Any]) -> bool:
                raise ValueError("Processing error")

            worker.register_handler("test_queue", error_handler)

            job_data = {"job_id": "123"}
            result = worker.process_job("test_queue", job_data)

            assert result is False
            mock_redis.move_to_dead_letter.assert_called_once()

    def test_process_job_no_handler(self) -> None:
        """Test processing job without registered handler."""
        from app.workers.redis_worker import RedisWorker

        worker = RedisWorker()

        job_data = {"job_id": "123"}
        result = worker.process_job("unregistered_queue", job_data)

        assert result is False


class TestRedisWorkerPolling:
    """Tests for queue polling."""

    def test_poll_queues_with_job(self) -> None:
        """Test polling queues when job is available."""
        with patch("app.workers.redis_worker.redis_service") as mock_redis:
            from app.workers.redis_worker import RedisWorker

            worker = RedisWorker()

            processed = []

            def test_handler(job_data: Dict[str, Any]) -> bool:
                processed.append(job_data)
                return True

            worker.register_handler("test_queue", test_handler)

            job_data = {"job_id": "123"}
            mock_redis.dequeue.return_value = job_data

            result = worker.poll_queues()

            assert result is True
            assert len(processed) == 1

    def test_poll_queues_empty(self) -> None:
        """Test polling empty queues."""
        with patch("app.workers.redis_worker.redis_service") as mock_redis:
            from app.workers.redis_worker import RedisWorker

            worker = RedisWorker()
            worker.register_handler("test_queue", lambda x: True)

            mock_redis.dequeue.return_value = None

            result = worker.poll_queues()

            assert result is False

    def test_poll_queues_error(self) -> None:
        """Test polling queues with error."""
        with patch("app.workers.redis_worker.redis_service") as mock_redis:
            from app.workers.redis_worker import RedisWorker

            worker = RedisWorker()
            worker.register_handler("test_queue", lambda x: True)

            mock_redis.dequeue.side_effect = Exception("Connection error")

            result = worker.poll_queues()

            assert result is None


class TestRedisWorkerRunOnce:
    """Tests for run_once method."""

    def test_run_once_processes_single_job(self) -> None:
        """Test run_once processes exactly one job."""
        with patch("app.workers.redis_worker.redis_service") as mock_redis:
            from app.workers.redis_worker import RedisWorker

            worker = RedisWorker()

            jobs_processed = []

            def test_handler(job_data: Dict[str, Any]) -> bool:
                jobs_processed.append(job_data)
                return True

            worker.register_handler("test_queue", test_handler)

            mock_redis.dequeue.return_value = {"job_id": "123"}

            result = worker.run_once()

            assert result is True
            assert len(jobs_processed) == 1

    def test_run_once_no_jobs(self) -> None:
        """Test run_once with no jobs available."""
        with patch("app.workers.redis_worker.redis_service") as mock_redis:
            from app.workers.redis_worker import RedisWorker

            worker = RedisWorker()
            worker.register_handler("test_queue", lambda x: True)

            mock_redis.dequeue.return_value = None

            result = worker.run_once()

            assert result is False


class TestRedisWorkerStartStop:
    """Tests for worker start/stop."""

    def test_stop_worker(self) -> None:
        """Test stopping the worker."""
        from app.workers.redis_worker import RedisWorker

        worker = RedisWorker()
        worker.running = True

        worker.stop()

        assert worker.running is False

    def test_worker_initial_state(self) -> None:
        """Test worker initial state."""
        from app.workers.redis_worker import RedisWorker

        worker = RedisWorker()

        assert worker.running is False
        assert len(worker.handlers) == 0
        assert worker.poll_interval == 1


class TestRetryUtils:
    """Tests for retry utilities."""

    def test_retry_with_backoff_success(self) -> None:
        """Test successful function call without retry."""
        from app.workers.utils.retry import retry_with_backoff

        call_count = 0

        @retry_with_backoff(max_retries=3, base_delay=0.01)
        def successful_func() -> str:
            nonlocal call_count
            call_count += 1
            return "success"

        result = successful_func()

        assert result == "success"
        assert call_count == 1

    def test_retry_with_backoff_eventual_success(self) -> None:
        """Test retry leading to eventual success."""
        from app.workers.utils.retry import retry_with_backoff

        call_count = 0

        @retry_with_backoff(max_retries=3, base_delay=0.01)
        def flaky_func() -> str:
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ValueError("Temporary error")
            return "success"

        result = flaky_func()

        assert result == "success"
        assert call_count == 3

    def test_retry_with_backoff_all_failures(self) -> None:
        """Test all retries exhausted."""
        from app.workers.utils.retry import retry_with_backoff

        call_count = 0

        @retry_with_backoff(max_retries=2, base_delay=0.01)
        def always_fails() -> str:
            nonlocal call_count
            call_count += 1
            raise ValueError("Permanent error")

        with pytest.raises(ValueError, match="Permanent error"):
            always_fails()

        assert call_count == 3  # Initial + 2 retries

    def test_retryable_error(self) -> None:
        """Test RetryableError exception."""
        from app.workers.utils.retry import RetryableError

        error = RetryableError("Should retry")
        assert str(error) == "Should retry"

    def test_non_retryable_error(self) -> None:
        """Test NonRetryableError exception."""
        from app.workers.utils.retry import NonRetryableError

        error = NonRetryableError("Should not retry")
        assert str(error) == "Should not retry"
