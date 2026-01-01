"""
Celery application configuration for parallel background workers.

This module configures Celery to use Redis as both the broker and result backend.
Workers process transcription jobs in parallel for faster processing.

Usage:
    # Start worker with 10 concurrent workers
    celery -A app.workers.celery_app worker --loglevel=info --concurrency=10

    # Start Flower monitoring dashboard
    celery -A app.workers.celery_app flower --port=5555
"""

import os

from celery import Celery

# Redis URL from environment or default
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

# Create Celery app
celery_app = Celery(
    "tazkara",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=["app.workers.tasks.celery_transcription"],
)

# Celery configuration
celery_app.conf.update(
    # Task settings
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    # Worker settings
    worker_prefetch_multiplier=1,  # One task at a time per worker
    worker_concurrency=10,  # Default 10 parallel workers
    # Task execution settings
    task_acks_late=True,  # Acknowledge after task completion
    task_reject_on_worker_lost=True,  # Requeue if worker crashes
    # Retry settings
    task_default_retry_delay=5,  # 5 seconds base delay
    task_max_retries=3,
    # Result settings
    result_expires=3600,  # Results expire after 1 hour
    # Queue settings
    task_default_queue="transcription_jobs",
    task_queues={
        "transcription_jobs": {
            "exchange": "transcription_jobs",
            "routing_key": "transcription",
        },
        "high_priority": {
            "exchange": "high_priority",
            "routing_key": "high",
        },
    },
    # Rate limiting (optional)
    task_annotations={
        "app.workers.tasks.celery_transcription.transcribe_chunk": {
            "rate_limit": "100/m",  # Max 100 tasks per minute
        },
    },
)


# Optional: Configure task routes
celery_app.conf.task_routes = {
    "app.workers.tasks.celery_transcription.transcribe_chunk": {"queue": "transcription_jobs"},
    "app.workers.tasks.celery_transcription.assemble_transcript": {"queue": "transcription_jobs"},
}
