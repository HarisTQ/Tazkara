"""
History Log Module - Manage user recording history.

This module provides functions to create, retrieve, and manage
history log entries for user recordings.
"""

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from supabase import Client

logger = logging.getLogger(__name__)


def get_user_history(client: Client, user_id: str) -> List[Dict[str, Any]]:
    """
    Get all history logs for a user.

    Args:
        client: Supabase client
        user_id: User ID

    Returns:
        List of history log entries
    """
    response = (
        client.table("history_log")
        .select("*")
        .eq("user_id", user_id)
        .order("created_at", desc=True)
        .execute()
    )
    return getattr(response, "data", [])


def get_history_entry(client: Client, history_id: str, user_id: str) -> Optional[Dict[str, Any]]:
    """
    Get a specific history log entry.

    Args:
        client: Supabase client
        history_id: History entry ID
        user_id: User ID (for authorization)

    Returns:
        History entry or None if not found
    """
    response = (
        client.table("history_log")
        .select("*")
        .eq("id", history_id)
        .eq("user_id", user_id)
        .single()
        .execute()
    )
    return getattr(response, "data", None)


def _build_history_data(
    user_id: str,
    recording_id: str,
    optional_fields: Dict[str, Any],
) -> Dict[str, Any]:
    """Build history data dictionary from optional fields."""
    now = datetime.now()
    history_data: Dict[str, Any] = {
        "user_id": user_id,
        "recording_id": recording_id,
        "interaction_date": now.date().isoformat(),
    }

    field_names = [
        "transcription_id",
        "title",
        "summary",
        "full_text",
        "people_mentioned",
        "topics",
        "categories",
        "interaction_date",
        "location",
        "action_items",
        "key_decisions",
        "sentiment",
        "metadata",
    ]

    for field in field_names:
        if optional_fields.get(field):
            history_data[field] = optional_fields[field]

    return history_data


def create_history_entry(
    client: Client,
    user_id: str,
    recording_id: str,
    transcription_id: Optional[str] = None,
    title: Optional[str] = None,
    summary: Optional[str] = None,
    full_text: Optional[str] = None,
    people_mentioned: Optional[List[str]] = None,
    topics: Optional[List[str]] = None,
    categories: Optional[List[str]] = None,
    interaction_date: Optional[str] = None,
    location: Optional[str] = None,
    action_items: Optional[List[str]] = None,
    key_decisions: Optional[List[str]] = None,
    sentiment: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Create a new history log entry.

    Args:
        client: Supabase client
        user_id: User ID
        recording_id: Recording ID
        ... other optional fields

    Returns:
        Created history entry
    """
    optional_fields = {
        "transcription_id": transcription_id,
        "title": title,
        "summary": summary,
        "full_text": full_text,
        "people_mentioned": people_mentioned,
        "topics": topics,
        "categories": categories,
        "interaction_date": interaction_date,
        "location": location,
        "action_items": action_items,
        "key_decisions": key_decisions,
        "sentiment": sentiment,
        "metadata": metadata,
    }

    history_data = _build_history_data(user_id, recording_id, optional_fields)

    response = client.table("history_log").insert(history_data).execute()
    data = getattr(response, "data", [])

    if not data:
        raise ValueError("Failed to create history entry")

    result: Dict[str, Any] = data[0]
    return result


def delete_history_entry(client: Client, history_id: str, user_id: str) -> bool:
    """
    Delete a history log entry.

    Args:
        client: Supabase client
        history_id: History entry ID
        user_id: User ID (for authorization)

    Returns:
        True if deleted successfully
    """
    client.table("history_log").delete().eq("id", history_id).eq("user_id", user_id).execute()
    return True


def get_history_by_recording(
    client: Client, recording_id: str, user_id: str
) -> Optional[Dict[str, Any]]:
    """
    Get history entry for a specific recording.

    Args:
        client: Supabase client
        recording_id: Recording ID
        user_id: User ID

    Returns:
        History entry or None
    """
    response = (
        client.table("history_log")
        .select("*")
        .eq("recording_id", recording_id)
        .eq("user_id", user_id)
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    data = getattr(response, "data", [])
    return data[0] if data else None


# ============================================================================
# TRANSCRIPTION FUNCTIONS
# ============================================================================


def create_transcription(
    client: Client,
    recording_id: str,
    user_id: str,
    transcript: str,
    provider: str,
    confidence: Optional[float] = None,
    language_code: Optional[str] = None,
    detected_language: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Create or update a transcription entry for a recording.

    Uses upsert to update existing transcription if one exists for the recording.

    Args:
        client: Supabase client
        recording_id: Recording ID
        user_id: User ID
        transcript: The transcribed text
        provider: Transcription provider (google, openai_whisper, etc)
        confidence: Confidence score (0-1)
        language_code: Language code provided
        detected_language: Auto-detected language
        metadata: Additional metadata

    Returns:
        Created or updated transcription entry
    """
    transcription_data: Dict[str, Any] = {
        "recording_id": recording_id,
        "user_id": user_id,
        "transcript": transcript,
        "provider": provider,
    }

    if confidence is not None:
        transcription_data["confidence"] = confidence
    if language_code:
        transcription_data["language_code"] = language_code
    if detected_language:
        transcription_data["detected_language"] = detected_language
    if metadata:
        transcription_data["metadata"] = metadata

    response = (
        client.table("transcriptions")
        .upsert(transcription_data, on_conflict="recording_id")
        .execute()
    )
    data = getattr(response, "data", [])

    if not data:
        raise ValueError("Failed to create/update transcription entry")

    result: Dict[str, Any] = data[0]
    return result


def get_transcription_by_recording(client: Client, recording_id: str) -> Optional[Dict[str, Any]]:
    """
    Get transcription for a specific recording.

    Args:
        client: Supabase client
        recording_id: Recording ID

    Returns:
        Transcription entry or None
    """
    response = (
        client.table("transcriptions")
        .select("*")
        .eq("recording_id", recording_id)
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    data = getattr(response, "data", [])
    return data[0] if data else None


def update_history_with_transcription(
    client: Client,
    recording_id: str,
    user_id: str,
    transcription_id: str,
    full_text: str,
) -> Optional[Dict[str, Any]]:
    """
    Update history entry with transcription data.

    Args:
        client: Supabase client
        recording_id: Recording ID
        user_id: User ID
        transcription_id: Transcription ID
        full_text: Full transcription text

    Returns:
        Updated history entry or None
    """
    logger.info("DEBUG: update_history_with_transcription called")
    logger.info(f"DEBUG: recording_id={recording_id}, transcription_id={transcription_id}")

    # Check if history entry exists
    history = get_history_by_recording(client, recording_id, user_id)
    logger.info(f"DEBUG: Found existing history: {history}")

    if history:
        # Update existing history
        history_id = history["id"]
        logger.info(f"DEBUG: Updating history id={history_id}, trans_id={transcription_id}")
        response = (
            client.table("history_log")
            .update({"transcription_id": transcription_id, "full_text": full_text})
            .eq("id", history["id"])
            .execute()
        )
        data = getattr(response, "data", [])
        logger.info(f"DEBUG: Update response data: {data}")
        return data[0] if data else None
    else:
        # Create new history entry
        logger.info(f"DEBUG: Creating new history entry with transcription_id={transcription_id}")
        return create_history_entry(
            client=client,
            user_id=user_id,
            recording_id=recording_id,
            transcription_id=transcription_id,
            full_text=full_text,
        )
