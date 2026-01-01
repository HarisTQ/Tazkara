"""
Application lifecycle events - startup and shutdown handlers.
"""

import logging
from typing import Callable

from fastapi import FastAPI

logger = logging.getLogger(__name__)


def create_start_app_handler(app: FastAPI) -> Callable:
    """Create startup event handler."""

    async def start_app() -> None:
        logger.info("Starting Tazkara Platform API...")

        # Initialize logging
        from app.core.logging import setup_logging

        setup_logging()

        # Validate configuration
        from app.core.config import settings

        settings.validate()
        logger.info(f"App version: {settings.APP_VERSION}")
        logger.info(f"Debug mode: {settings.DEBUG}")

        # Initialize database connection pool (if needed)
        # from app.db.session import init_db_pool
        # await init_db_pool()

        logger.info("Tazkara Platform API started successfully")

    return start_app


def create_stop_app_handler(app: FastAPI) -> Callable:
    """Create shutdown event handler."""

    async def stop_app() -> None:
        logger.info("Shutting down Tazkara Platform API...")

        # Close database connections
        # from app.db.session import close_db_pool
        # await close_db_pool()

        # Cleanup any background tasks
        # ...

        logger.info("Tazkara Platform API shut down complete")

    return stop_app


def register_events(app: FastAPI) -> None:
    """Register startup and shutdown events with the app."""
    app.add_event_handler("startup", create_start_app_handler(app))
    app.add_event_handler("shutdown", create_stop_app_handler(app))
