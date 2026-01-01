"""
Recording data access repository.
"""

from typing import Any, Dict, List, Optional, cast

from supabase import Client

from app.repositories.base import BaseRepository


class RecordingRepository(BaseRepository):
    """Repository for recording data access."""

    def __init__(self, client: Client):
        super().__init__(client, "recordings")

    def get_by_user(self, user_id: str, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """Get all recordings for a user."""
        result = (
            self._table()
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .range(offset, offset + limit - 1)
            .execute()
        )
        return result.data or []

    def get_by_storage_path(self, storage_path: str) -> Optional[Dict[str, Any]]:
        """Get recording by storage path."""
        result = self._table().select("*").eq("storage_path", storage_path).single().execute()
        return cast(Optional[Dict[str, Any]], result.data)

    def update_status(self, recording_id: str, status: str) -> Optional[Dict[str, Any]]:
        """Update recording status."""
        updated = self.update(recording_id, {"status": status})
        if updated is None:
            return None
        return dict(updated)  # <-- convert to dict if needed
