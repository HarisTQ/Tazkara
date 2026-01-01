"""
Recording endpoints for file upload and management.

Includes:
- Direct file upload endpoints (existing)
- Session-based chunked upload endpoints (new - independent system)
"""

import logging
import uuid
from typing import Any, List, Optional

from fastapi import APIRouter, File, Form, Header, HTTPException, Query, UploadFile

from app.core.config import get_supabase_client, settings
from app.services.auth_service import auth_service
from app.services.chunk_service import chunk_service
from app.services.storage_service import storage_service

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Recordings"])


@router.post("/recordings")
async def upload_recording(
    file: UploadFile = File(...),
    detected_language: Optional[str] = Form(None),
    authorization: Optional[str] = Header(None),
) -> Any:
    """
    Upload a new audio recording to Supabase Storage.

    Args:
        file: Audio file to upload
        detected_language: Language detected during recording (optional)
        authorization: Bearer token for authentication (optional)

    Returns:
        Recording metadata including storage path and public URL
    """
    try:
        # Get user ID from token if provided
        user_id = auth_service.get_user_id_from_token(authorization)

        # Read file content
        content = await file.read()
        filename = file.filename or f"{uuid.uuid4()}.wav"
        content_type = file.content_type or "audio/wav"

        # Upload to storage
        result = storage_service.upload_file(
            file_content=content,
            filename=filename,
            content_type=content_type,
            user_id=user_id,
        )

        # Update with detected language if provided
        if detected_language:
            client = get_supabase_client()
            client.table("recordings").update({"detected_language": detected_language}).eq(
                "id", result["id"]
            ).execute()
            result["detected_language"] = detected_language

        # Create history entry
        if user_id:
            from app.core.history import create_history_entry

            client = get_supabase_client()
            create_history_entry(
                client=client,
                user_id=user_id,
                recording_id=result["id"],
            )

        return result

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@router.get("/recordings")
async def list_recordings(
    authorization: Optional[str] = Header(None),
    limit: int = Query(default=50, ge=1, le=100),
) -> List[Any]:
    """List all recordings."""
    try:
        client = get_supabase_client()
        query = client.table("recordings").select("*").order("created_at", desc=True).limit(limit)

        # Filter by user if authenticated
        user_id = auth_service.get_user_id_from_token(authorization)
        if user_id:
            query = query.eq("user_id", user_id)

        response = query.execute()
        return response.data or []

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list recordings: {str(e)}")


@router.get("/recordings/chunk-config")
async def get_chunk_config() -> Any:
    """
    Get chunking configuration for client-side recording.

    Returns:
        Configuration values for chunk duration, size limits, and recording limits.
        Frontend should use these values to split audio recordings.
    """
    return {
        # Chunk settings
        "chunk_duration_seconds": settings.CHUNK_DURATION_SECONDS,
        "chunk_duration_ms": settings.CHUNK_DURATION_MS,
        "chunk_max_size_mb": settings.CHUNK_MAX_SIZE_MB,
        "recommended_format": "audio/m4a",
        "supported_formats": ["audio/m4a", "audio/mp4", "audio/wav", "audio/webm"],
        # Recording limits
        "max_recording_minutes": settings.MAX_RECORDING_MINUTES,
        "max_recording_seconds": settings.MAX_RECORDING_SECONDS,
        "max_recording_ms": settings.MAX_RECORDING_MS,
        "max_chunks": settings.MAX_CHUNKS,
    }


@router.get("/recordings/{recording_id}", include_in_schema=False)
async def get_recording(recording_id: str) -> Any:
    """Get a specific recording by ID."""
    try:
        client = get_supabase_client()
        response = client.table("recordings").select("*").eq("id", recording_id).single().execute()

        if not response.data:
            raise HTTPException(status_code=404, detail="Recording not found")

        return response.data

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get recording: {str(e)}")


@router.delete("/recordings/{recording_id}")
async def delete_recording(
    recording_id: str,
    authorization: Optional[str] = Header(None),
) -> Any:
    """Delete a recording and its associated data."""
    try:
        client = get_supabase_client()

        # Get recording to find storage path
        response = (
            client.table("recordings")
            .select("storage_path, user_id")
            .eq("id", recording_id)
            .single()
            .execute()
        )

        if not response.data:
            raise HTTPException(status_code=404, detail="Recording not found")

        record = response.data

        # Check ownership if authenticated
        user_id = auth_service.get_user_id_from_token(authorization)
        if user_id and record.get("user_id") and record["user_id"] != user_id:
            raise HTTPException(status_code=403, detail="Not authorized to delete this recording")

        # Delete from storage
        if record.get("storage_path"):
            storage_service.delete_file(record["storage_path"])

        # Delete from database
        client.table("recordings").delete().eq("id", recording_id).execute()

        return {"success": True, "deleted_id": recording_id}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete recording: {str(e)}")


@router.delete("/recordings")
async def delete_all_recordings(
    authorization: Optional[str] = Header(None),
    confirm: bool = Query(default=False, description="Must be true to confirm deletion"),
) -> Any:
    """Delete all recordings (requires confirmation)."""
    if not confirm:
        raise HTTPException(
            status_code=400,
            detail="Set confirm=true to delete all recordings",
        )

    try:
        client = get_supabase_client()

        # Get all recordings
        query = client.table("recordings").select("id, storage_path, user_id")

        # Filter by user if authenticated
        user_id = auth_service.get_user_id_from_token(authorization)
        if user_id:
            query = query.eq("user_id", user_id)

        response = query.execute()
        recordings = response.data or []

        deleted_count = 0
        for record in recordings:
            try:
                # Delete from storage
                if record.get("storage_path"):
                    storage_service.delete_file(record["storage_path"])

                # Delete from database
                client.table("recordings").delete().eq("id", record["id"]).execute()
                deleted_count += 1
            except Exception as e:
                logger.warning(f"Failed to delete recording {record.get('id')}: {e}")

        return {"success": True, "deleted_count": deleted_count}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete recordings: {str(e)}")


# ==============================================================================
# SESSION-BASED CHUNKED UPLOAD ENDPOINTS
# These are independent of the direct upload system above.
# Can be removed without affecting the main recording flow.
# ==============================================================================


@router.post("/recordings/sessions/start")
async def start_recording_session(
    session_id: Optional[str] = Query(None),
    authorization: Optional[str] = Header(None),
) -> Any:
    """
    Create a new recording session for chunked uploads.

    Args:
        session_id: Optional custom session ID (auto-generated if not provided)
        authorization: Bearer token for authentication (optional)

    Returns:
        Session data with session_id and recording_id
    """
    try:
        user_id = auth_service.get_user_id_from_token(authorization)
        result = chunk_service.create_session(user_id=user_id, session_id=session_id)

        return {
            "session_id": result.get("session_id"),
            "recording_id": result.get("id"),
            "status": result.get("status"),
            "created_at": result.get("created_at"),
            "chunk_config": {
                "chunk_duration_seconds": settings.CHUNK_DURATION_SECONDS,
                "chunk_duration_ms": settings.CHUNK_DURATION_MS,
                "chunk_max_size_mb": settings.CHUNK_MAX_SIZE_MB,
            },
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create session: {str(e)}")


@router.post("/recordings/sessions/{session_id}/chunks")
async def upload_chunk(
    session_id: str,
    file: UploadFile = File(...),
    chunk_number: int = Form(...),
    duration_ms: Optional[int] = Form(None),
    provider: str = Form("openai"),
    authorization: Optional[str] = Header(None),
) -> Any:
    """
    Upload an audio chunk to a recording session.

    Args:
        session_id: Recording session ID
        file: Audio file (chunk)
        chunk_number: Chunk sequence number (1, 2, 3, ...)
        duration_ms: Duration of this chunk in milliseconds (optional)
        provider: Transcription provider (openai, google, uplift, gemini)
        authorization: Bearer token for authentication (optional)

    Returns:
        Chunk metadata including transcription job ID
    """
    try:
        # Validate file type
        if file.content_type and not file.content_type.startswith("audio/"):
            raise HTTPException(status_code=400, detail="Invalid file type. Must be audio.")

        # Validate provider
        valid_providers = ["openai", "google", "uplift", "gemini"]
        if provider not in valid_providers:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid provider. Must be one of: {valid_providers}",
            )

        user_id = auth_service.get_user_id_from_token(authorization)

        result = await chunk_service.upload_chunk(
            session_id=session_id,
            chunk_number=chunk_number,
            file=file,
            duration_ms=duration_ms,
            user_id=user_id,
            provider=provider,
        )

        return {
            "chunk_id": result.get("id"),
            "recording_id": result.get("recording_id"),
            "chunk_number": result.get("chunk_number"),
            "status": result.get("status"),
            "file_url": result.get("file_url"),
            "file_size": result.get("file_size"),
            "duration_ms": result.get("duration_ms"),
            "transcription_job_id": result.get("transcription_job_id"),
            "created_at": result.get("created_at"),
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chunk upload failed: {str(e)}")


@router.post("/recordings/sessions/{session_id}/complete")
async def complete_recording_session(
    session_id: str,
    authorization: Optional[str] = Header(None),
) -> Any:
    """
    Finalize a recording session.

    Args:
        session_id: Recording session ID
        authorization: Bearer token for authentication (optional)

    Returns:
        Updated session data with final stats
    """
    try:
        user_id = auth_service.get_user_id_from_token(authorization)
        result = chunk_service.complete_session(session_id=session_id, user_id=user_id)

        return {
            "session_id": result.get("session_id"),
            "recording_id": result.get("id"),
            "status": result.get("status"),
            "total_chunks": result.get("total_chunks"),
            "total_duration_ms": result.get("total_duration_ms"),
            "completed_at": result.get("completed_at"),
            "file_url": result.get("file_url"),  # Merged audio file URL
            "storage_path": result.get("storage_path"),
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to complete session: {str(e)}")


@router.get("/recordings/sessions/{session_id}/status")
async def get_recording_session_status(
    session_id: str,
    authorization: Optional[str] = Header(None),
) -> Any:
    """
    Get recording session status with progress information.

    Args:
        session_id: Recording session ID
        authorization: Bearer token for authentication (optional)

    Returns:
        Status information including progress percentage
    """
    try:
        user_id = auth_service.get_user_id_from_token(authorization)
        return chunk_service.get_session_status(session_id=session_id, user_id=user_id)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get status: {str(e)}")


@router.get("/recordings/sessions/{session_id}/chunks")
async def get_session_chunks(
    session_id: str,
    authorization: Optional[str] = Header(None),
) -> List[Any]:
    """
    Get all chunks for a recording session.

    Args:
        session_id: Recording session ID
        authorization: Bearer token for authentication (optional)

    Returns:
        List of chunk metadata
    """
    try:
        user_id = auth_service.get_user_id_from_token(authorization)

        # Verify session access
        recording = chunk_service.get_session(session_id)
        if not recording:
            raise HTTPException(status_code=404, detail="Session not found")

        if user_id and recording.get("user_id") and recording["user_id"] != user_id:
            raise HTTPException(status_code=403, detail="Not authorized")

        return chunk_service.get_chunks(session_id)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get chunks: {str(e)}")


@router.delete("/recordings/sessions/{session_id}")
async def delete_recording_session(
    session_id: str,
    authorization: Optional[str] = Header(None),
) -> Any:
    """
    Delete a recording session and all its chunks.

    Args:
        session_id: Recording session ID
        authorization: Bearer token for authentication (optional)

    Returns:
        Success status
    """
    try:
        user_id = auth_service.get_user_id_from_token(authorization)
        chunk_service.delete_session(session_id=session_id, user_id=user_id)

        return {"success": True, "deleted_session_id": session_id}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete session: {str(e)}")
