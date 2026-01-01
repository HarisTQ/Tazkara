#!/usr/bin/env python3
"""
Start the Redis background worker.

Usage:
    python scripts/start_worker.py

The worker will:
1. Connect to Redis
2. Listen for jobs on configured queues
3. Process transcription jobs asynchronously
"""

import logging
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv  # noqa: E402

# Load environment variables
load_dotenv()

from app.services.redis_service import redis_service  # noqa: E402
from app.workers.redis_worker import worker  # noqa: E402
from app.workers.tasks.transcription import transcribe_chunk_handler  # noqa: E402

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    """Start the background worker."""
    logger.info("Starting Tazkara background worker...")

    # Check Redis connection
    if not redis_service.ping():
        logger.error("Failed to connect to Redis. Exiting.")
        sys.exit(1)

    health = redis_service.health_check()
    logger.info(f"Redis connected: {health}")

    # Register task handlers
    worker.register_handler(
        redis_service.TRANSCRIPTION_QUEUE,
        transcribe_chunk_handler,
    )

    # Log queue stats
    stats = redis_service.get_transcription_queue_stats()
    logger.info(f"Queue stats: {stats}")

    # Start worker
    logger.info("Worker ready, starting main loop...")
    worker.start()


if __name__ == "__main__":
    main()
