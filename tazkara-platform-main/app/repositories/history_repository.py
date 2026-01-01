"""
History data access repository.
"""

from typing import Any, Dict, List, Optional, cast

from supabase import Client

from app.repositories.base import BaseRepository


class HistoryRepository(BaseRepository):
    """Repository for history data access."""

    def __init__(self, client: Client):
        super().__init__(client, "history")

    def get_by_user(self, user_id: str, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """Get all history entries for a user."""
        result = (
            self._table()
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .range(offset, offset + limit - 1)
            .execute()
        )
        return result.data or []

    def get_by_recording(self, recording_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """Get history entry by recording ID."""
        result = (
            self._table()
            .select("*")
            .eq("recording_id", recording_id)
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
        return result.data[0] if result.data else None

    def get_entry(self, history_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific history entry for a user."""
        result = (
            self._table().select("*").eq("id", history_id).eq("user_id", user_id).single().execute()
        )
        return cast(Optional[Dict[str, Any]], result.data)
