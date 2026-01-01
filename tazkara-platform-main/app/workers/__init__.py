"""
Background workers for async task processing.

Workers consume jobs from Redis queues and process them asynchronously.

Two worker options available:
1. RedisWorker - Simple polling-based worker (single process)
2. Celery - Production-grade parallel workers (10+ concurrent)

Usage (Celery):
    # Start 10 parallel workers
    celery -A app.workers.celery_app worker --loglevel=info --concurrency=10

    # Start Flower monitoring dashboard
    celery -A app.workers.celery_app flower --port=5555
"""

from app.workers.celery_app import celery_app
from app.workers.redis_worker import RedisWorker

__all__ = ["RedisWorker", "celery_app"]
