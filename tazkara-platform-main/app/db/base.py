"""
Database base configuration.
"""

from typing import Any

from supabase import Client


class DatabaseBase:
    """Base class for database operations."""

    def __init__(self, client: Client):
        self.client = client

    def table(self, name: str) -> Any:
        """Get a table reference."""
        return self.client.table(name)
