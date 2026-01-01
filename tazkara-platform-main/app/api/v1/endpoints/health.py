"""
Health check and version endpoints.
"""

import os
import sys
from datetime import datetime

import redis
from fastapi import APIRouter

from app.core.config import get_supabase_client, settings

router = APIRouter(tags=["Health"])


@router.get("/")
def read_root():
    """Root endpoint."""
    return {"message": "Hello, World!"}


@router.get("/api/health")
def health_check():
    """
    Health check endpoint for monitoring and load balancers.

    Returns:
        Dict with status, version, and dependency health checks
    """
    health_status = {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "python_version": (
            f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
        ),
        "timestamp": datetime.now().isoformat(),
        "dependencies": {},
    }

    # Check Supabase connection
    try:
        get_supabase_client()
        health_status["dependencies"]["supabase"] = "connected"
    except Exception as e:
        health_status["dependencies"]["supabase"] = f"error: {str(e)}"
        health_status["status"] = "degraded"

    # Check Google Cloud credentials
    try:
        if os.path.exists(settings.GOOGLE_APPLICATION_CREDENTIALS):
            health_status["dependencies"]["google_cloud_speech"] = "credentials_found"
        else:
            health_status["dependencies"]["google_cloud_speech"] = "credentials_missing"
            health_status["status"] = "degraded"
    except Exception:
        health_status["dependencies"]["google_cloud_speech"] = "error"
        health_status["status"] = "degraded"

    # Check OpenAI API key
    if settings.OPENAI_API_KEY:
        key = settings.OPENAI_API_KEY
        masked_key = f"{key[:8]}...{key[-4:]}" if len(key) > 12 else "***"
        health_status["dependencies"]["openai"] = f"configured ({masked_key})"
    else:
        health_status["dependencies"]["openai"] = "not_configured"
        health_status["status"] = "degraded"

    # Check Redis connection
    try:
        redis_client = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)
        redis_client.ping()
        redis_client.close()
        health_status["dependencies"]["redis"] = "connected"
    except Exception as e:
        health_status["dependencies"]["redis"] = f"error: {str(e)}"
        health_status["status"] = "degraded"

    # Check Celery workers
    try:
        from app.workers.celery_app import celery_app

        # Ping Celery workers with a short timeout
        inspect = celery_app.control.inspect(timeout=2.0)
        active_workers = inspect.ping()

        if active_workers:
            node_count = len(active_workers)
            # Get stats to find total concurrency (processes)
            stats = inspect.stats()
            total_processes = 0
            if stats:
                for worker_stats in stats.values():
                    pool = worker_stats.get("pool", {})
                    total_processes += pool.get("max-concurrency", 1)

            health_status["dependencies"]["celery"] = {
                "status": "connected",
                "nodes": node_count,
                "total_processes": total_processes or node_count,
            }
        else:
            health_status["dependencies"]["celery"] = "no_workers_available"
            health_status["status"] = "degraded"
    except Exception as e:
        health_status["dependencies"]["celery"] = f"error: {str(e)}"
        health_status["status"] = "degraded"

    return health_status


@router.get("/version")
def get_version():
    """Get API version to verify deployment."""
    return {"version": settings.APP_VERSION, "status": "ok"}
