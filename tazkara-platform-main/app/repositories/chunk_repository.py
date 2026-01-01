"""
Recording chunk data access repository.
"""

from typing import Any, Dict, List, Optional, cast

from supabase import Client

from app.repositories.base import BaseRepository


class ChunkRepository(BaseRepository):
    """Repository for recording chunk data access."""

    def __init__(self, client: Client):
        super().__init__(client, "recording_chunks")

    def get_by_recording_id(self, recording_id: str, limit: int = 1000) -> List[Dict[str, Any]]:
        """Get all chunks for a recording, ordered by chunk number."""
        result = (
            self._table()
            .select("*")
            .eq("recording_id", recording_id)
            .order("chunk_number", desc=False)
            .limit(limit)
            .execute()
        )
        return result.data or []

    def get_by_recording_and_number(
        self, recording_id: str, chunk_number: int
    ) -> Optional[Dict[str, Any]]:
        """Get a specific chunk by recording ID and chunk number."""
        result = (
            self._table()
            .select("*")
            .eq("recording_id", recording_id)
            .eq("chunk_number", chunk_number)
            .maybe_single()
            .execute()
        )
        return cast(Optional[Dict[str, Any]], result.data)

    def get_transcribed_count(self, recording_id: str) -> int:
        """Get count of transcribed chunks for a recording."""
        result = (
            self._table()
            .select("id", count="exact")
            .eq("recording_id", recording_id)
            .eq("status", "transcribed")
            .execute()
        )
        return result.count or 0

    def get_by_status(self, status: str, limit: int = 100) -> List[Dict[str, Any]]:
        """Get chunks by status (for processing queue)."""
        result = (
            self._table()
            .select("*")
            .eq("status", status)
            .order("created_at", desc=False)
            .limit(limit)
            .execute()
        )
        return result.data or []

    def update_status(
        self, chunk_id: str, status: str, error_message: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """Update chunk status."""
        update_data: Dict[str, Any] = {"status": status}
        if error_message:
            update_data["error_message"] = error_message
        return self.update(chunk_id, update_data)

    def update_transcript(self, chunk_id: str, transcript: str) -> Optional[Dict[str, Any]]:
        """Update chunk transcript."""
        return self.update(
            chunk_id,
            {"transcript": transcript, "status": "transcribed"},
        )

    def set_transcription_job(self, chunk_id: str, job_id: str) -> Optional[Dict[str, Any]]:
        """Set transcription job ID for a chunk."""
        return self.update(
            chunk_id,
            {"transcription_job_id": job_id, "status": "queued"},
        )
