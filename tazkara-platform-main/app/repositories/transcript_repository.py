"""
Transcript data access repository.
"""

from typing import Any, Dict, List, Optional, cast

from supabase import Client

from app.repositories.base import BaseRepository


class TranscriptRepository(BaseRepository):
    """Repository for transcript data access."""

    def __init__(self, client: Client):
        super().__init__(client, "transcriptions")

    def get_by_recording(self, recording_id: str) -> Optional[Dict[str, Any]]:
        """Get transcript by recording ID."""
        result = (
            self._table()
            .select("*")
            .eq("recording_id", recording_id)
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
        return result.data[0] if result.data else None

    def get_by_user(self, user_id: str, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """Get all transcripts for a user."""
        result = (
            self._table()
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .range(offset, offset + limit - 1)
            .execute()
        )
        return result.data or []

    def upsert_by_recording(self, recording_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Upsert transcript by recording ID."""
        data["recording_id"] = recording_id
        result = self._table().upsert(data).execute()
        return cast(Dict[str, Any], result.data[0] if result.data else {})
