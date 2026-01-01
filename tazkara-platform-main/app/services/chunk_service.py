"""
Chunk service for session-based audio chunk uploads.

This service is independent of the main recording flow.
It can be removed without affecting the existing recording system.
"""

import logging
import os
import subprocess  # nosec B404
import tempfile
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, cast

import httpx
from fastapi import HTTPException, UploadFile

from app.core.config import get_supabase_client, settings
from app.services.redis_service import redis_service

logger = logging.getLogger(__name__)


class ChunkService:
    """
    Service for managing chunked audio uploads.

    This is a separate system from the direct file upload flow.
    Chunks are stored in a separate table (recording_chunks) and
    linked to recordings via recording_id.
    """

    def __init__(self) -> None:
        self._client = None
        self.bucket_name = settings.STORAGE_BUCKET

    @property
    def client(self) -> Any:
        """Lazy load Supabase client."""
        if self._client is None:
            self._client = get_supabase_client()
        return self._client

    # ==================== Session Management ====================

    def create_session(
        self,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Create a new recording session for chunked uploads.

        Args:
            user_id: Optional user ID for ownership
            session_id: Optional custom session ID

        Returns:
            Session data with recording_id and session_id
        """
        if not session_id:
            session_id = str(uuid.uuid4())

        recording_id = str(uuid.uuid4())

        recording_data: Dict[str, Any] = {
            "id": recording_id,
            "session_id": session_id,
            "filename": f"session_{session_id[:8]}",
            "storage_path": f"sessions/{session_id}",
            "status": "active",
            "total_chunks": 0,
            "total_duration_ms": 0,
        }

        if user_id:
            recording_data["user_id"] = user_id

        result = self.client.table("recordings").insert(recording_data).execute()

        if not result.data:
            raise HTTPException(status_code=500, detail="Failed to create session")

        return cast(Dict[str, Any], result.data[0])

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get recording by session ID."""
        result = (
            self.client.table("recordings")
            .select("*")
            .eq("session_id", session_id)
            .maybe_single()
            .execute()
        )
        return cast(Optional[Dict[str, Any]], result.data)

    def complete_session(
        self,
        session_id: str,
        user_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Mark a recording session as complete and merge all chunks.

        Args:
            session_id: Session ID to complete
            user_id: Optional user ID for authorization check

        Returns:
            Updated recording data with merged file_url
        """
        recording = self.get_session(session_id)
        if not recording:
            raise HTTPException(status_code=404, detail="Session not found")

        # Allow completing sessions that are "active" or "transcribed"
        # "transcribed" means Celery already finished transcription automatically
        allowed_statuses = ["active", "transcribed"]
        if recording["status"] not in allowed_statuses:
            raise HTTPException(
                status_code=400,
                detail=f"Session cannot be completed (status: {recording['status']})",
            )

        # Authorization check
        if user_id and recording.get("user_id") and recording["user_id"] != user_id:
            raise HTTPException(status_code=403, detail="Not authorized")

        recording_id = recording["id"]

        # Get final stats from chunks
        chunks = self.get_chunks(session_id)
        total_chunks = len(chunks)
        total_duration_ms = sum(c.get("duration_ms") or 0 for c in chunks)

        # Validate: at least 1 chunk must be uploaded
        if total_chunks == 0:
            raise HTTPException(
                status_code=400,
                detail="No chunks uploaded. Please upload at least one audio chunk "
                "via POST /recordings/sessions/{session_id}/chunks before completing.",
            )

        # Merge chunks into single file
        merged_file_url = None
        merged_storage_path = None
        if chunks:
            try:
                merged_file_url, merged_storage_path = self._merge_chunks(
                    session_id, recording_id, chunks
                )
                logger.info(f"Merged {total_chunks} chunks into {merged_storage_path}")
            except Exception as e:
                logger.error(f"Failed to merge chunks: {e}")
                # Continue without merge - chunks are still accessible

        # Update recording with merged file
        update_data: Dict[str, Any] = {
            "status": "completed",
            "total_chunks": total_chunks,
            "total_duration_ms": total_duration_ms,
            "completed_at": datetime.utcnow().isoformat(),
        }

        if merged_file_url:
            update_data["file_url"] = merged_file_url
        if merged_storage_path:
            update_data["storage_path"] = merged_storage_path

        result = (
            self.client.table("recordings").update(update_data).eq("id", recording_id).execute()
        )

        if not result.data:
            raise HTTPException(status_code=500, detail="Failed to complete session")

        return cast(Dict[str, Any], result.data[0])

    def _merge_chunks(
        self,
        session_id: str,
        recording_id: str,
        chunks: List[Dict[str, Any]],
    ) -> tuple[str, str]:
        """
        Download and merge all audio chunks into a single file using ffmpeg.

        Args:
            session_id: Session ID
            recording_id: Recording ID
            chunks: List of chunk metadata (sorted by chunk_number)

        Returns:
            Tuple of (file_url, storage_path) for the merged file
        """
        # Create temp directory for processing
        with tempfile.TemporaryDirectory() as temp_dir:
            # Download all chunks
            chunk_files: List[str] = []
            for chunk in sorted(chunks, key=lambda c: c["chunk_number"]):
                chunk_url = chunk.get("file_url")
                if not chunk_url:
                    continue

                # Download chunk
                chunk_path = os.path.join(temp_dir, f"chunk_{chunk['chunk_number']:04d}.m4a")
                try:
                    with httpx.Client(timeout=60.0) as client:
                        response = client.get(chunk_url)
                        response.raise_for_status()
                        with open(chunk_path, "wb") as f:
                            f.write(response.content)
                    chunk_files.append(chunk_path)
                    logger.debug(f"Downloaded chunk {chunk['chunk_number']}")
                except Exception as e:
                    logger.warning(f"Failed to download chunk {chunk['chunk_number']}: {e}")

            if not chunk_files:
                raise Exception("No chunks could be downloaded")

            # Merge using ffmpeg
            logger.info(f"Merging {len(chunk_files)} chunks with ffmpeg...")

            # Create concat file for ffmpeg
            concat_file = os.path.join(temp_dir, "concat.txt")
            with open(concat_file, "w") as f:
                for chunk_path in chunk_files:
                    f.write(f"file '{chunk_path}'\n")

            # Output merged file
            merged_filename = f"recording_{recording_id}.m4a"
            merged_path = os.path.join(temp_dir, merged_filename)

            # Run ffmpeg concat
            cmd = [
                "ffmpeg",
                "-y",  # Overwrite output
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                concat_file,
                "-c",
                "copy",  # Copy without re-encoding
                merged_path,
            ]

            try:
                result = subprocess.run(  # nosec B603
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=300,  # 5 minute timeout
                )
                if result.returncode != 0:
                    logger.error(f"ffmpeg error: {result.stderr}")
                    raise Exception(f"ffmpeg failed: {result.stderr}")
                logger.info(f"Exported merged file: {merged_path}")
            except subprocess.TimeoutExpired:
                raise Exception("ffmpeg merge timeout")
            except FileNotFoundError:
                raise Exception("ffmpeg not installed")

            # Upload to storage
            storage_path = f"recordings/{recording_id}/{merged_filename}"
            with open(merged_path, "rb") as f:
                merged_content = f.read()

            try:
                self.client.storage.from_(self.bucket_name).upload(
                    storage_path, merged_content, {"content-type": "audio/m4a"}
                )
            except Exception as e:
                # File might already exist, try to update
                logger.warning(f"Upload failed, trying update: {e}")
                self.client.storage.from_(self.bucket_name).update(
                    storage_path, merged_content, {"content-type": "audio/m4a"}
                )

            file_url = self.client.storage.from_(self.bucket_name).get_public_url(storage_path)

            return file_url, storage_path

    def get_session_status(
        self,
        session_id: str,
        user_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Get session status with progress info.

        Args:
            session_id: Session ID
            user_id: Optional user ID for authorization

        Returns:
            Status dict with progress percentage
        """
        recording = self.get_session(session_id)
        if not recording:
            raise HTTPException(status_code=404, detail="Session not found")

        # Authorization check
        if user_id and recording.get("user_id") and recording["user_id"] != user_id:
            raise HTTPException(status_code=403, detail="Not authorized")

        chunks = self.get_chunks(session_id)
        chunks_uploaded = len(chunks)
        chunks_transcribed = sum(1 for c in chunks if c.get("status") == "transcribed")

        progress = 0
        if chunks_uploaded > 0:
            progress = int((chunks_transcribed / chunks_uploaded) * 100)

        remaining = chunks_uploaded - chunks_transcribed
        estimated = f"{remaining}s" if remaining > 0 else None

        return {
            "session_id": session_id,
            "recording_id": recording["id"],
            "status": recording["status"],
            "chunks_uploaded": chunks_uploaded,
            "chunks_transcribed": chunks_transcribed,
            "total_chunks": recording.get("total_chunks", chunks_uploaded),
            "progress": progress,
            "total_duration_ms": recording.get("total_duration_ms", 0),
            "estimated_completion": estimated,
            "created_at": recording.get("created_at"),
            "completed_at": recording.get("completed_at"),
        }

    # ==================== Chunk Management ====================

    def get_chunks(self, session_id: str) -> List[Dict[str, Any]]:
        """Get all chunks for a session."""
        recording = self.get_session(session_id)
        if not recording:
            return []

        result = (
            self.client.table("recording_chunks")
            .select("*")
            .eq("recording_id", recording["id"])
            .order("chunk_number", desc=False)
            .execute()
        )
        return result.data or []

    def get_chunk_by_number(self, session_id: str, chunk_number: int) -> Optional[Dict[str, Any]]:
        """Get a specific chunk by session and number."""
        recording = self.get_session(session_id)
        if not recording:
            return None

        try:
            result = (
                self.client.table("recording_chunks")
                .select("*")
                .eq("recording_id", recording["id"])
                .eq("chunk_number", chunk_number)
                .execute()
            )
            if result.data and len(result.data) > 0:
                return cast(Dict[str, Any], result.data[0])
            return None
        except Exception as e:
            logger.warning(f"Error getting chunk {chunk_number}: {e}")
            return None

    def _get_user_transcription_settings(self, user_id: Optional[str]) -> Dict[str, Optional[str]]:
        """
        Get user's transcription provider and API key from their profile.

        Args:
            user_id: User ID

        Returns:
            Dict with provider and api_key (or None if not set)
        """
        if not user_id:
            return {"provider": None, "api_key": None}

        try:
            result = (
                self.client.table("profiles")
                .select("transcription_provider, transcription_api_key")
                .eq("id", user_id)
                .maybe_single()
                .execute()
            )

            if result.data:
                return {
                    "provider": result.data.get("transcription_provider"),
                    "api_key": result.data.get("transcription_api_key"),
                }
        except Exception as e:
            logger.warning(f"Failed to get user transcription settings: {e}")

        return {"provider": None, "api_key": None}

    async def upload_chunk(
        self,
        session_id: str,
        chunk_number: int,
        file: UploadFile,
        duration_ms: Optional[int] = None,
        user_id: Optional[str] = None,
        provider: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Upload an audio chunk.

        Args:
            session_id: Session ID
            chunk_number: Chunk sequence number (1, 2, 3, ...)
            file: Audio file
            duration_ms: Chunk duration in milliseconds
            user_id: Optional user ID for authorization
            provider: Override transcription provider (uses user's profile setting if not provided)

        Returns:
            Chunk metadata with transcription job ID
        """
        # Get session
        recording = self.get_session(session_id)
        if not recording:
            raise HTTPException(status_code=404, detail="Session not found")

        if recording["status"] != "active":
            raise HTTPException(
                status_code=400,
                detail=f"Session is not active (status: {recording['status']})",
            )

        # Authorization check
        if user_id and recording.get("user_id") and recording["user_id"] != user_id:
            raise HTTPException(status_code=403, detail="Not authorized")

        recording_id = recording["id"]

        # Get user's transcription settings from profile
        user_settings = self._get_user_transcription_settings(user_id)
        effective_provider = provider or user_settings.get("provider") or "openai"
        user_api_key = user_settings.get("api_key")

        # Idempotency: return existing chunk if already uploaded
        existing = self.get_chunk_by_number(session_id, chunk_number)
        if existing:
            logger.info(f"Chunk {chunk_number} already exists for session {session_id}")
            return existing

        # Validate recording duration limit (15 minutes max)
        current_duration_ms = recording.get("total_duration_ms", 0)
        new_chunk_duration_ms = duration_ms or settings.CHUNK_DURATION_MS

        # Check if adding this chunk would exceed the limit
        if current_duration_ms + new_chunk_duration_ms > settings.MAX_RECORDING_MS:
            remaining_ms = settings.MAX_RECORDING_MS - current_duration_ms
            remaining_sec = remaining_ms // 1000

            raise HTTPException(
                status_code=400,
                detail=f"Maximum recording limit exceeded. "
                f"Limit: {settings.MAX_RECORDING_MINUTES} minutes. "
                f"Current: {current_duration_ms // 1000}s. "
                f"Remaining: {remaining_sec}s. "
                f"This chunk: {new_chunk_duration_ms // 1000}s.",
            )

        # Also check chunk count as backup
        if chunk_number > settings.MAX_CHUNKS:
            raise HTTPException(
                status_code=400,
                detail=f"Maximum chunk limit exceeded. "
                f"Limit: {settings.MAX_CHUNKS} chunks. "
                f"Received chunk: {chunk_number}",
            )

        # Validate sequence
        chunks = self.get_chunks(session_id)
        if chunks:
            max_num = max(c["chunk_number"] for c in chunks)
            if chunk_number > max_num + 1:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid sequence. Expected {max_num + 1}, got {chunk_number}",
                )

        # Read file
        content = await file.read()
        filename = file.filename or f"chunk_{chunk_number:04d}.m4a"
        content_type = file.content_type or "audio/m4a"

        # Upload to storage
        chunk_id = str(uuid.uuid4())
        ext = filename.rsplit(".", 1)[-1] if "." in filename else "m4a"
        storage_path = f"sessions/{session_id}/chunk_{chunk_number:04d}.{ext}"

        try:
            self.client.storage.from_(self.bucket_name).upload(
                storage_path, content, {"content-type": content_type}
            )
        except Exception as e:
            logger.error(f"Storage upload failed: {e}")
            raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

        file_url = self.client.storage.from_(self.bucket_name).get_public_url(storage_path)

        # Save chunk metadata
        chunk_data = {
            "id": chunk_id,
            "recording_id": recording_id,
            "chunk_number": chunk_number,
            "storage_path": storage_path,
            "file_url": file_url,
            "file_size": len(content),
            "content_type": content_type,
            "duration_ms": duration_ms,
            "status": "uploaded",
        }

        result = self.client.table("recording_chunks").insert(chunk_data).execute()

        if not result.data:
            raise HTTPException(status_code=500, detail="Failed to save chunk")

        chunk: Dict[str, Any] = result.data[0]

        # Update recording stats
        self.client.table("recordings").update(
            {
                "total_chunks": len(chunks) + 1,
                "total_duration_ms": recording.get("total_duration_ms", 0) + (duration_ms or 0),
            }
        ).eq("id", recording_id).execute()

        # Queue transcription job with user's provider/key (using Celery)
        job_id = self._queue_transcription(
            chunk_id=chunk_id,
            file_url=file_url,
            provider=effective_provider,
            api_key=user_api_key,
            recording_id=recording_id,
            session_id=session_id,
            use_celery=True,  # Use Celery for parallel processing
        )
        if job_id:
            chunk["transcription_job_id"] = job_id
            chunk["status"] = "queued"

        return chunk

    def _queue_transcription(
        self,
        chunk_id: str,
        file_url: str,
        provider: str = "openai",
        api_key: Optional[str] = None,
        recording_id: Optional[str] = None,
        session_id: Optional[str] = None,
        use_celery: bool = True,
    ) -> Optional[str]:
        """
        Queue transcription job for a chunk.

        Args:
            chunk_id: Chunk ID
            file_url: URL to audio file
            provider: Transcription provider (openai, google, uplift, gemini)
            api_key: User's API key for the provider (optional, uses system default if not provided)
            recording_id: Recording ID (required for Celery)
            session_id: Session ID (required for Celery SSE)
            use_celery: If True, use Celery (parallel). If False, use simple Redis.

        Jobs are queued for async processing by workers.
        """
        try:
            job_id = str(uuid.uuid4())

            # Update chunk status in DB
            self.client.table("recording_chunks").update(
                {
                    "transcription_job_id": job_id,
                    "status": "queued",
                }
            ).eq("id", chunk_id).execute()

            if use_celery and recording_id and session_id:
                # Use Celery for parallel processing (10+ workers)
                from app.workers.tasks.celery_transcription import transcribe_chunk

                # Queue task with Celery (pass user's API key if provided)
                task = transcribe_chunk.delay(
                    chunk_id=chunk_id,
                    recording_id=recording_id,
                    session_id=session_id,
                    file_url=file_url,
                    provider=provider,
                    api_key=api_key,  # User's API key (or None for system default)
                )
                logger.info(
                    f"Queued Celery task {task.id} for chunk {chunk_id} with provider={provider}"
                )
                return str(task.id)
            else:
                # Fallback to simple Redis queue (single worker)
                success = redis_service.enqueue_transcription(
                    job_id=job_id,
                    chunk_id=chunk_id,
                    file_url=file_url,
                    provider=provider,
                    created_at=datetime.utcnow().isoformat(),
                )

                if success:
                    logger.info(f"Queued Redis job {job_id} for chunk {chunk_id}")
                else:
                    logger.warning(f"Failed to queue job {job_id}, but tracked in DB")

                return job_id

        except Exception as e:
            logger.error(f"Failed to queue job: {e}")
            # Still return job_id - job is tracked in DB
            return str(uuid.uuid4())

    def delete_session(
        self,
        session_id: str,
        user_id: Optional[str] = None,
    ) -> bool:
        """
        Delete a session and all its chunks.

        Args:
            session_id: Session ID to delete
            user_id: Optional user ID for authorization

        Returns:
            True if deleted successfully
        """
        recording = self.get_session(session_id)
        if not recording:
            raise HTTPException(status_code=404, detail="Session not found")

        # Authorization check
        if user_id and recording.get("user_id") and recording["user_id"] != user_id:
            raise HTTPException(status_code=403, detail="Not authorized")

        recording_id = recording["id"]

        # Delete chunks from storage
        chunks = self.get_chunks(session_id)
        for chunk in chunks:
            try:
                if chunk.get("storage_path"):
                    self.client.storage.from_(self.bucket_name).remove([chunk["storage_path"]])
            except Exception as e:
                logger.warning(f"Failed to delete chunk file: {e}")

        # Delete chunks from DB (cascade should handle this, but be explicit)
        self.client.table("recording_chunks").delete().eq("recording_id", recording_id).execute()

        # Delete recording
        self.client.table("recordings").delete().eq("id", recording_id).execute()

        return True


# Singleton instance
chunk_service = ChunkService()
