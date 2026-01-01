"""
History service for managing history entries.
"""

import logging
from typing import Any, Dict, List, Optional

from app.core.config import get_supabase_client

logger = logging.getLogger(__name__)


class HistoryService:
    """Service for managing history entries."""

    def get_all(self, user_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Get all history entries for a specific user."""
        client = get_supabase_client()
        try:
            response = (
                client.table("history_log")
                .select("*")
                .eq("user_id", user_id)
                .order("created_at", desc=True)
                .limit(limit)
                .execute()
            )
            return response.data or []
        except Exception as e:
            logger.error(f"Failed to get history entries for user {user_id}: {e}")
            return []

    def get_by_id(self, history_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """Get a single history entry by ID, ensuring user ownership."""
        from app.core.history import get_history_entry

        client = get_supabase_client()
        try:
            return get_history_entry(client=client, history_id=history_id, user_id=user_id)
        except Exception as e:
            logger.error(f"Failed to get history entry {history_id} for user {user_id}: {e}")
            return None

    def create(
        self,
        user_id: str,
        recording_id: str,
        title: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Create a new history entry."""
        from app.core.history import create_history_entry

        client = get_supabase_client()
        try:
            # The core function already handles the logic
            return create_history_entry(
                client=client,
                user_id=user_id,
                recording_id=recording_id,
                title=title,
            )
        except Exception as e:
            logger.error(f"Failed to create history entry for user {user_id}: {e}")
            return None

    def delete(self, history_id: str, user_id: str) -> bool:
        """Delete a history entry, ensuring user ownership."""
        from app.core.history import delete_history_entry

        client = get_supabase_client()
        try:
            return delete_history_entry(client=client, history_id=history_id, user_id=user_id)
        except Exception as e:
            logger.error(f"Failed to delete history entry {history_id} for user {user_id}: {e}")
            return False

    def update_with_transcription(
        self,
        recording_id: str,
        user_id: str,
        transcription_id: str,
        full_text: str,
    ) -> bool:
        """Update history entry with transcription ID."""
        from app.core.history import update_history_with_transcription

        client = get_supabase_client()

        try:
            update_history_with_transcription(
                client=client,
                recording_id=recording_id,
                user_id=user_id,
                transcription_id=transcription_id,
                full_text=full_text,
            )
            return True
        except Exception as e:
            logger.error(f"Failed to update history with transcription: {e}")
            return False


# Singleton instance
history_service = HistoryService()
