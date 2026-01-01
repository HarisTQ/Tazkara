"""
Redis-based background worker for processing queued jobs.

Simple worker that polls Redis queues and processes jobs.
Can be run as a separate process alongside the FastAPI app.
"""

import logging
import signal
import time
from typing import Any, Callable, Dict, Optional

from app.services.redis_service import redis_service

logger = logging.getLogger(__name__)


class RedisWorker:
    """
    Background worker that processes jobs from Redis queues.

    Usage:
        worker = RedisWorker()
        worker.register_handler("transcription_jobs", transcribe_handler)
        worker.start()
    """

    def __init__(self) -> None:
        self.handlers: Dict[str, Callable[[Dict[str, Any]], bool]] = {}
        self.running = False
        self.poll_interval = 1  # seconds

    def register_handler(
        self,
        queue_name: str,
        handler: Callable[[Dict[str, Any]], bool],
    ) -> None:
        """
        Register a handler function for a queue.

        Args:
            queue_name: Name of the Redis queue
            handler: Function that processes job data, returns True on success
        """
        self.handlers[queue_name] = handler
        logger.info(f"Registered handler for queue: {queue_name}")

    def process_job(self, queue_name: str, job_data: Dict[str, Any]) -> bool:
        """
        Process a single job.

        Args:
            queue_name: Name of the queue the job came from
            job_data: Job data to process

        Returns:
            True if job was processed successfully
        """
        handler = self.handlers.get(queue_name)
        if not handler:
            logger.error(f"No handler registered for queue: {queue_name}")
            return False

        try:
            logger.info(f"Processing job from {queue_name}: {job_data.get('job_id', 'unknown')}")
            success = handler(job_data)

            if not success:
                logger.warning("Job failed, moving to dead letter queue")
                redis_service.move_to_dead_letter(
                    job_data,
                    error="Handler returned False",
                    original_queue=queue_name,
                )
            return success

        except Exception as e:
            logger.error(f"Job processing error: {e}")
            redis_service.move_to_dead_letter(
                job_data,
                error=str(e),
                original_queue=queue_name,
            )
            return False

    def poll_queues(self) -> Optional[bool]:
        """
        Poll all registered queues for jobs.

        Returns:
            True if a job was processed, False if queues empty, None on error
        """
        for queue_name in self.handlers.keys():
            try:
                job_data = redis_service.dequeue(queue_name, timeout=0)
                if job_data:
                    return self.process_job(queue_name, job_data)
            except Exception as e:
                logger.error(f"Error polling queue {queue_name}: {e}")
                return None
        return False

    def start(self) -> None:
        """Start the worker loop."""
        self.running = True

        # Setup graceful shutdown
        def signal_handler(sig: int, frame: Any) -> None:
            logger.info("Shutdown signal received")
            self.stop()

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

        logger.info(f"Worker starting, polling queues: {list(self.handlers.keys())}")

        while self.running:
            try:
                # Check Redis connection
                if not redis_service.ping():
                    logger.error("Redis connection lost, waiting...")
                    time.sleep(5)
                    continue

                # Poll for jobs
                result = self.poll_queues()

                # If no jobs, wait before polling again
                if result is False:
                    time.sleep(self.poll_interval)

            except Exception as e:
                logger.error(f"Worker error: {e}")
                time.sleep(5)

        logger.info("Worker stopped")

    def stop(self) -> None:
        """Stop the worker loop."""
        self.running = False

    def run_once(self) -> Optional[bool]:
        """
        Process one job from any queue (for testing).

        Returns:
            True if job processed, False if no jobs, None on error
        """
        return self.poll_queues()


# Singleton instance
worker = RedisWorker()
