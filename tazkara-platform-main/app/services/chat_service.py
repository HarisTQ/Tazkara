"""
Chat service for AI-powered conversations.
"""

import logging
from typing import Any, Dict, List, Optional, cast

from app.core.config import get_supabase_client

logger = logging.getLogger(__name__)


class ChatService:
    """Service for handling AI chat operations."""

    def __init__(self):
        self._assistant = None

    @property
    def assistant(self):
        """Lazy load the AudioChatAssistant."""
        if self._assistant is None:
            from app.core.chat import AudioChatAssistant

            self._assistant = AudioChatAssistant()
        return self._assistant

    def get_transcript_for_history(self, history_id: str) -> Optional[str]:
        """Get transcript text for a history entry."""
        client = get_supabase_client()

        try:
            # Get history entry with recording_id and transcription_id
            history_response = (
                client.table("history_log")
                .select("recording_id, transcription_id")
                .eq("id", history_id)
                .single()
                .execute()
            )

            if not history_response.data:
                return None

            history_data = history_response.data
            recording_id = history_data.get("recording_id")
            transcription_id = history_data.get("transcription_id")

            # Try to get transcript from transcriptions table first
            if transcription_id:
                trans_response = (
                    client.table("transcriptions")
                    .select("transcript")
                    .eq("id", transcription_id)
                    .single()
                    .execute()
                )
                if trans_response.data and trans_response.data.get("transcript"):
                    return str(trans_response.data["transcript"])

            # Try to get transcript from recordings table
            if recording_id:
                rec_response = (
                    client.table("recordings")
                    .select("transcript")
                    .eq("id", recording_id)
                    .single()
                    .execute()
                )
                if rec_response.data and rec_response.data.get("transcript"):
                    return str(rec_response.data["transcript"])

            # Try to get transcript from transcriptions by recording_id
            if recording_id:
                trans_by_rec = (
                    client.table("transcriptions")
                    .select("transcript")
                    .eq("recording_id", recording_id)
                    .order("created_at", desc=True)
                    .limit(1)
                    .execute()
                )
                if trans_by_rec.data and trans_by_rec.data[0].get("transcript"):
                    return str(trans_by_rec.data[0]["transcript"])

            return None

        except Exception as e:
            logger.error(f"Failed to get transcript for history {history_id}: {e}")
            return None

    def get_history_title(self, history_id: str) -> Optional[str]:
        """Get the title for a history entry."""
        client = get_supabase_client()
        try:
            response = (
                client.table("history_log").select("title").eq("id", history_id).single().execute()
            )
            if response.data:
                return cast(Optional[str], response.data.get("title"))
            return None
        except Exception as e:
            logger.error(f"Failed to get history title: {e}")
            return None

    def chat(
        self,
        history_id: str,
        message: str,
        user_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Send a chat message and get a context-aware AI response.
        The AI will determine the user's intent and respond in the user's language.
        """
        # Get transcript context from the database
        transcript = self.get_transcript_for_history(history_id)

        if not transcript:
            return {
                "success": False,
                "error": "No transcript found for this history entry",
                "history_id": history_id,
            }

        # Get AI response using the new general-purpose processor
        response = self.assistant.process_query(query=message, transcript=transcript)

        # Save the conversation to the database
        if user_id:
            self._save_chat_messages(history_id, user_id, message, response)

        # Get the recording title for the response
        recording_title = self.get_history_title(history_id)

        return {
            "success": True,
            "history_id": history_id,
            "assistantResponse": response,
            "recording_title": recording_title or "",
            "user_message": message,
        }

    def _save_chat_messages(
        self,
        history_id: str,
        user_id: str,
        user_message: str,
        assistant_response: str,
    ) -> None:
        """Save chat messages to database."""
        client = get_supabase_client()

        try:
            messages = [
                {
                    "meeting_id": history_id,
                    "user_id": user_id,
                    "role": "user",
                    "message": user_message,
                },
                {
                    "meeting_id": history_id,
                    "user_id": user_id,
                    "role": "assistant",
                    "message": assistant_response,
                },
            ]

            client.table("chat_messages").insert(messages).execute()

        except Exception as e:
            logger.error(f"Failed to save chat messages: {e}")

    def get_chat_messages(self, history_id: str) -> List[Dict[str, Any]]:
        """Get all chat messages for a history entry."""
        client = get_supabase_client()

        try:
            response = (
                client.table("chat_messages").select("*").eq("meeting_id", history_id).execute()
            )

            return response.data or []

        except Exception as e:
            logger.error(f"Failed to get chat messages: {e}")
            return []

    def delete_chat_messages(self, history_id: str) -> bool:
        """Delete all chat messages for a history entry."""
        client = get_supabase_client()

        try:
            client.table("chat_messages").delete().eq("meeting_id", history_id).execute()
            return True
        except Exception as e:
            logger.error(f"Failed to delete chat messages: {e}")
            return False


# Singleton instance
chat_service = ChatService()
