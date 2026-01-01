"""
Application configuration and settings.
"""

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

# Load environment variables from .env file
env_path = Path(__file__).parent.parent.parent / ".env"
load_dotenv(dotenv_path=env_path, override=True)


class Settings:
    """Application settings loaded from environment variables."""

    # Supabase
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
    SUPABASE_SERVICE_KEY: str = (
        os.getenv("SUPABASE_SERVICE_KEY")
        or os.getenv("SUPABASE_SERVCE_KEY")  # Handle typo
        or os.getenv("SUPABASE_SERVICE_ROLE_KEY")
        or os.getenv("SUPABASE_KEY")
        or ""
    )
    SUPABASE_ANON_KEY: str = os.getenv("SUPABASE_ANON_KEY", "")

    # OpenAI
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")

    # Google Cloud
    GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
    GOOGLE_APPLICATION_CREDENTIALS: str = os.getenv(
        "GOOGLE_APPLICATION_CREDENTIALS", "windy-nova-471104-p8-d094fdffa8e8.json"
    )

    # Uplift AI
    UPLIFTAI_KEY: str = os.getenv("UPLIFTAI_KEY", "")

    # Storage
    STORAGE_BUCKET: str = "recordings"

    # Chunking Configuration
    CHUNK_DURATION_SECONDS: int = 30  # Audio chunk duration
    CHUNK_DURATION_MS: int = 30000  # Same in milliseconds
    CHUNK_MAX_SIZE_MB: int = 10  # Maximum chunk file size

    # Recording Limits
    MAX_RECORDING_MINUTES: int = 15  # Maximum recording duration
    MAX_RECORDING_SECONDS: int = 15 * 60  # 900 seconds
    MAX_RECORDING_MS: int = 15 * 60 * 1000  # 900,000 ms
    MAX_CHUNKS: int = 30  # 15 min ÷ 30 sec = 30 chunks

    # Redis Configuration
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    # App
    APP_VERSION: str = (
        "2025-12-1-restructure, and transcript api updation, addition of roman urdu as well"
    )
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"

    def validate(self) -> None:
        """Validate required settings are present."""
        if not self.SUPABASE_URL or not self.SUPABASE_SERVICE_KEY:
            available_keys = [k for k in os.environ.keys() if "SUPABASE" in k.upper()]
            keys_str = ", ".join(available_keys) if available_keys else "none"
            raise RuntimeError(
                f"SUPABASE_URL and SUPABASE_SERVICE_KEY must be set.\n"
                f"Found Supabase-related keys: {keys_str}"
            )


settings = Settings()


@lru_cache(maxsize=1)
def get_supabase_client() -> Any:
    """Get cached Supabase client instance."""
    from supabase import create_client

    settings.validate()
    return create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_KEY)
