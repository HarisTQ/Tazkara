"""
Utility helper functions.
"""

import uuid as uuid_lib
from typing import Optional


def get_file_extension(filename: str, default: str = "wav") -> str:
    """Extract file extension from filename."""
    if "." in filename:
        return filename.rsplit(".", 1)[-1]
    return default


def generate_uuid() -> str:
    """Generate a new UUID string."""
    return str(uuid_lib.uuid4())


def mask_api_key(key: str, show_chars: int = 8) -> str:
    """Mask an API key for display, showing only first and last characters."""
    if not key:
        return "***"
    if len(key) <= show_chars * 2:
        return "***"
    return f"{key[:show_chars]}...{key[-4:]}"


def safe_get(data: dict, key: str, default: Optional[str] = None) -> Optional[str]:
    """Safely get a value from a dictionary."""
    return data.get(key, default) if data else default
