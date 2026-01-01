"""
Comprehensive tests for chunk service and repository to boost coverage.
"""

# from datetime import datetime
from typing import Any, Dict, Optional
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException, UploadFile

# Sample test data
TEST_SESSION_ID = "test-session-123"
TEST_RECORDING_ID = "test-recording-456"
TEST_CHUNK_ID = "test-chunk-789"
TEST_USER_ID = "test-user-id"


def create_mock_recording(
    session_id: str = TEST_SESSION_ID,
    recording_id: str = TEST_RECORDING_ID,
    status: str = "active",
    user_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Create mock recording data."""
    data = {
        "id": recording_id,
        "session_id": session_id,
        "filename": f"session_{session_id[:8]}",
        "storage_path": f"sessions/{session_id}",
        "status": status,
        "total_chunks": 0,
        "total_duration_ms": 0,
        "created_at": "2025-01-15T10:00:00Z",
    }
    if user_id:
        data["user_id"] = user_id
    return data


def create_mock_chunk(
    chunk_id: str = TEST_CHUNK_ID,
    recording_id: str = TEST_RECORDING_ID,
    chunk_number: int = 1,
    status: str = "uploaded",
) -> Dict[str, Any]:
    """Create mock chunk data."""
    return {
        "id": chunk_id,
        "recording_id": recording_id,
        "chunk_number": chunk_number,
        "storage_path": f"sessions/{TEST_SESSION_ID}/chunk_{chunk_number:04d}.m4a",
        "file_url": (
            f"https://test.supabase.co/storage/sessions/{TEST_SESSION_ID}/"
            f"chunk_{chunk_number:04d}.m4a"
        ),
        "file_size": 1024,
        "content_type": "audio/m4a",
        "duration_ms": 5000,
        "status": status,
        "transcription_job_id": None,
        "created_at": "2025-01-15T10:00:00Z",
    }


class TestChunkServiceCreateSession:
    """Tests for ChunkService.create_session"""

    def test_create_session_success(self, mock_env_vars: None) -> None:
        """Test creating a session successfully."""
        with patch("app.services.chunk_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            recording_data = create_mock_recording()
            table_mock = MagicMock()
            table_mock.insert.return_value = table_mock
            table_mock.execute.return_value = MagicMock(data=[recording_data])
            mock_client.table.return_value = table_mock

            from app.services.chunk_service import ChunkService

            service = ChunkService()
            service._client = mock_client  # type: ignore[assignment]

            result = service.create_session()
            assert result["id"] == TEST_RECORDING_ID
            assert result["session_id"] == TEST_SESSION_ID

    def test_create_session_with_user_id(self, mock_env_vars: None) -> None:
        """Test creating a session with user ID."""
        with patch("app.services.chunk_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            recording_data = create_mock_recording(user_id=TEST_USER_ID)
            table_mock = MagicMock()
            table_mock.insert.return_value = table_mock
            table_mock.execute.return_value = MagicMock(data=[recording_data])
            mock_client.table.return_value = table_mock

            from app.services.chunk_service import ChunkService

            service = ChunkService()
            service._client = mock_client  # type: ignore[assignment]

            result = service.create_session(user_id=TEST_USER_ID)
            assert result.get("user_id") == TEST_USER_ID

    def test_create_session_with_custom_session_id(self, mock_env_vars: None) -> None:
        """Test creating a session with custom session ID."""
        custom_id = "custom-session-id"
        with patch("app.services.chunk_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            recording_data = create_mock_recording(session_id=custom_id)
            table_mock = MagicMock()
            table_mock.insert.return_value = table_mock
            table_mock.execute.return_value = MagicMock(data=[recording_data])
            mock_client.table.return_value = table_mock

            from app.services.chunk_service import ChunkService

            service = ChunkService()
            service._client = mock_client  # type: ignore[assignment]

            result = service.create_session(session_id=custom_id)
            assert result["session_id"] == custom_id

    def test_create_session_failure(self, mock_env_vars: None) -> None:
        """Test session creation failure."""
        with patch("app.services.chunk_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            table_mock = MagicMock()
            table_mock.insert.return_value = table_mock
            table_mock.execute.return_value = MagicMock(data=None)
            mock_client.table.return_value = table_mock

            from app.services.chunk_service import ChunkService

            service = ChunkService()
            service._client = mock_client  # type: ignore[assignment]

            with pytest.raises(HTTPException) as exc_info:
                service.create_session()
            assert exc_info.value.status_code == 500


class TestChunkServiceGetSession:
    """Tests for ChunkService.get_session"""

    def test_get_session_found(self, mock_env_vars: None) -> None:
        """Test getting existing session."""
        with patch("app.services.chunk_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            recording_data = create_mock_recording()
            table_mock = MagicMock()
            table_mock.select.return_value = table_mock
            table_mock.eq.return_value = table_mock
            table_mock.maybe_single.return_value = table_mock
            table_mock.execute.return_value = MagicMock(data=recording_data)
            mock_client.table.return_value = table_mock

            from app.services.chunk_service import ChunkService

            service = ChunkService()
            service._client = mock_client  # type: ignore[assignment]

            result = service.get_session(TEST_SESSION_ID)
            assert result is not None
            assert result["session_id"] == TEST_SESSION_ID

    def test_get_session_not_found(self, mock_env_vars: None) -> None:
        """Test getting non-existent session."""
        with patch("app.services.chunk_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            table_mock = MagicMock()
            table_mock.select.return_value = table_mock
            table_mock.eq.return_value = table_mock
            table_mock.maybe_single.return_value = table_mock
            table_mock.execute.return_value = MagicMock(data=None)
            mock_client.table.return_value = table_mock

            from app.services.chunk_service import ChunkService

            service = ChunkService()
            service._client = mock_client  # type: ignore[assignment]

            result = service.get_session("nonexistent")
            assert result is None


class TestChunkServiceCompleteSession:
    """Tests for ChunkService.complete_session"""

    def test_complete_session_success(self, mock_env_vars: None) -> None:
        """Test completing a session."""
        with patch("app.services.chunk_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            recording_data = create_mock_recording()
            completed_data = {**recording_data, "status": "completed"}

            from app.services.chunk_service import ChunkService

            service = ChunkService()
            service._client = mock_client  # type: ignore[assignment]

            with patch.object(service, "get_session", return_value=recording_data):
                with patch.object(service, "get_chunks", return_value=[]):
                    table_mock = MagicMock()
                    table_mock.update.return_value = table_mock
                    table_mock.eq.return_value = table_mock
                    table_mock.execute.return_value = MagicMock(data=[completed_data])
                    mock_client.table.return_value = table_mock

                    result = service.complete_session(TEST_SESSION_ID)
                    assert result["status"] == "completed"

    def test_complete_session_not_found(self, mock_env_vars: None) -> None:
        """Test completing non-existent session."""
        with patch("app.services.chunk_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            from app.services.chunk_service import ChunkService

            service = ChunkService()
            service._client = mock_client  # type: ignore[assignment]

            with patch.object(service, "get_session", return_value=None):
                with pytest.raises(HTTPException) as exc_info:
                    service.complete_session(TEST_SESSION_ID)
                assert exc_info.value.status_code == 404

    def test_complete_session_already_completed(self, mock_env_vars: None) -> None:
        """Test completing already completed session."""
        with patch("app.services.chunk_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            recording_data = create_mock_recording(status="completed")

            from app.services.chunk_service import ChunkService

            service = ChunkService()
            service._client = mock_client  # type: ignore[assignment]

            with patch.object(service, "get_session", return_value=recording_data):
                with pytest.raises(HTTPException) as exc_info:
                    service.complete_session(TEST_SESSION_ID)
                assert exc_info.value.status_code == 400

    def test_complete_session_unauthorized(self, mock_env_vars: None) -> None:
        """Test completing session with wrong user."""
        with patch("app.services.chunk_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            recording_data = create_mock_recording(user_id="other-user")

            from app.services.chunk_service import ChunkService

            service = ChunkService()
            service._client = mock_client  # type: ignore[assignment]

            with patch.object(service, "get_session", return_value=recording_data):
                with pytest.raises(HTTPException) as exc_info:
                    service.complete_session(TEST_SESSION_ID, user_id=TEST_USER_ID)
                assert exc_info.value.status_code == 403


class TestChunkServiceGetSessionStatus:
    """Tests for ChunkService.get_session_status"""

    def test_get_session_status_success(self, mock_env_vars: None) -> None:
        """Test getting session status."""
        with patch("app.services.chunk_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            recording_data = create_mock_recording()
            chunks = [
                create_mock_chunk(chunk_number=1, status="transcribed"),
                create_mock_chunk(chunk_number=2, status="transcribed"),
                create_mock_chunk(chunk_number=3, status="uploaded"),
            ]

            from app.services.chunk_service import ChunkService

            service = ChunkService()
            service._client = mock_client  # type: ignore[assignment]

            with patch.object(service, "get_session", return_value=recording_data):
                with patch.object(service, "get_chunks", return_value=chunks):
                    result = service.get_session_status(TEST_SESSION_ID)
                    assert result["session_id"] == TEST_SESSION_ID
                    assert result["chunks_uploaded"] == 3
                    assert result["chunks_transcribed"] == 2
                    assert result["progress"] == 66

    def test_get_session_status_not_found(self, mock_env_vars: None) -> None:
        """Test getting status for non-existent session."""
        with patch("app.services.chunk_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            from app.services.chunk_service import ChunkService

            service = ChunkService()
            service._client = mock_client  # type: ignore[assignment]

            with patch.object(service, "get_session", return_value=None):
                with pytest.raises(HTTPException) as exc_info:
                    service.get_session_status(TEST_SESSION_ID)
                assert exc_info.value.status_code == 404

    def test_get_session_status_unauthorized(self, mock_env_vars: None) -> None:
        """Test getting status with wrong user."""
        with patch("app.services.chunk_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            recording_data = create_mock_recording(user_id="other-user")

            from app.services.chunk_service import ChunkService

            service = ChunkService()
            service._client = mock_client  # type: ignore[assignment]

            with patch.object(service, "get_session", return_value=recording_data):
                with pytest.raises(HTTPException) as exc_info:
                    service.get_session_status(TEST_SESSION_ID, user_id=TEST_USER_ID)
                assert exc_info.value.status_code == 403


class TestChunkServiceGetChunks:
    """Tests for ChunkService.get_chunks"""

    def test_get_chunks_success(self, mock_env_vars: None) -> None:
        """Test getting chunks."""
        with patch("app.services.chunk_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            recording_data = create_mock_recording()
            chunks = [create_mock_chunk(chunk_number=i) for i in range(1, 4)]

            table_mock = MagicMock()
            table_mock.select.return_value = table_mock
            table_mock.eq.return_value = table_mock
            table_mock.order.return_value = table_mock
            table_mock.execute.return_value = MagicMock(data=chunks)
            mock_client.table.return_value = table_mock

            from app.services.chunk_service import ChunkService

            service = ChunkService()
            service._client = mock_client  # type: ignore[assignment]

            with patch.object(service, "get_session", return_value=recording_data):
                result = service.get_chunks(TEST_SESSION_ID)
                assert len(result) == 3

    def test_get_chunks_session_not_found(self, mock_env_vars: None) -> None:
        """Test getting chunks for non-existent session."""
        with patch("app.services.chunk_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            from app.services.chunk_service import ChunkService

            service = ChunkService()
            service._client = mock_client  # type: ignore[assignment]

            with patch.object(service, "get_session", return_value=None):
                result = service.get_chunks("nonexistent")
                assert result == []


class TestChunkServiceGetChunkByNumber:
    """Tests for ChunkService.get_chunk_by_number"""

    def test_get_chunk_by_number_found(self, mock_env_vars: None) -> None:
        """Test getting specific chunk."""
        with patch("app.services.chunk_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            recording_data = create_mock_recording()
            chunk_data = create_mock_chunk(chunk_number=2)

            table_mock = MagicMock()
            table_mock.select.return_value = table_mock
            table_mock.eq.return_value = table_mock
            # Changed: now uses execute() directly, returns list
            table_mock.execute.return_value = MagicMock(data=[chunk_data])
            mock_client.table.return_value = table_mock

            from app.services.chunk_service import ChunkService

            service = ChunkService()
            service._client = mock_client  # type: ignore[assignment]

            with patch.object(service, "get_session", return_value=recording_data):
                result = service.get_chunk_by_number(TEST_SESSION_ID, 2)
                assert result is not None
                assert result["chunk_number"] == 2

    def test_get_chunk_by_number_session_not_found(self, mock_env_vars: None) -> None:
        """Test getting chunk for non-existent session."""
        with patch("app.services.chunk_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            from app.services.chunk_service import ChunkService

            service = ChunkService()
            service._client = mock_client  # type: ignore[assignment]

            with patch.object(service, "get_session", return_value=None):
                result = service.get_chunk_by_number("nonexistent", 1)
                assert result is None


class TestChunkServiceUploadChunk:
    """Tests for ChunkService.upload_chunk"""

    @pytest.mark.asyncio
    async def test_upload_chunk_success(self, mock_env_vars: None) -> None:
        """Test uploading a chunk."""
        with patch("app.services.chunk_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            recording_data = create_mock_recording()
            chunk_data = create_mock_chunk()

            # Mock storage
            storage_mock = MagicMock()
            storage_mock.upload.return_value = None
            storage_mock.get_public_url.return_value = "https://test.com/chunk.m4a"
            mock_client.storage.from_.return_value = storage_mock

            # Mock table
            table_mock = MagicMock()
            table_mock.insert.return_value = table_mock
            table_mock.update.return_value = table_mock
            table_mock.eq.return_value = table_mock
            table_mock.execute.return_value = MagicMock(data=[chunk_data])
            mock_client.table.return_value = table_mock

            from app.services.chunk_service import ChunkService

            service = ChunkService()
            service._client = mock_client  # type: ignore[assignment]

            # Create mock file
            mock_file = MagicMock(spec=UploadFile)
            mock_file.read = AsyncMock(return_value=b"audio data")
            mock_file.filename = "chunk_0001.m4a"
            mock_file.content_type = "audio/m4a"

            with patch.object(service, "get_session", return_value=recording_data):
                with patch.object(service, "get_chunk_by_number", return_value=None):
                    with patch.object(service, "get_chunks", return_value=[]):
                        result = await service.upload_chunk(
                            session_id=TEST_SESSION_ID,
                            chunk_number=1,
                            file=mock_file,
                            duration_ms=5000,
                        )
                        assert result is not None

    @pytest.mark.asyncio
    async def test_upload_chunk_session_not_found(self, mock_env_vars: None) -> None:
        """Test uploading chunk to non-existent session."""
        with patch("app.services.chunk_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            from app.services.chunk_service import ChunkService

            service = ChunkService()
            service._client = mock_client  # type: ignore[assignment]

            mock_file = MagicMock(spec=UploadFile)
            mock_file.read = AsyncMock(return_value=b"audio data")

            with patch.object(service, "get_session", return_value=None):
                with pytest.raises(HTTPException) as exc_info:
                    await service.upload_chunk(
                        session_id="nonexistent",
                        chunk_number=1,
                        file=mock_file,
                    )
                assert exc_info.value.status_code == 404

    @pytest.mark.asyncio
    async def test_upload_chunk_session_not_active(self, mock_env_vars: None) -> None:
        """Test uploading chunk to completed session."""
        with patch("app.services.chunk_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            recording_data = create_mock_recording(status="completed")

            from app.services.chunk_service import ChunkService

            service = ChunkService()
            service._client = mock_client  # type: ignore[assignment]

            mock_file = MagicMock(spec=UploadFile)
            mock_file.read = AsyncMock(return_value=b"audio data")

            with patch.object(service, "get_session", return_value=recording_data):
                with pytest.raises(HTTPException) as exc_info:
                    await service.upload_chunk(
                        session_id=TEST_SESSION_ID,
                        chunk_number=1,
                        file=mock_file,
                    )
                assert exc_info.value.status_code == 400

    @pytest.mark.asyncio
    async def test_upload_chunk_unauthorized(self, mock_env_vars: None) -> None:
        """Test uploading chunk with wrong user."""
        with patch("app.services.chunk_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            recording_data = create_mock_recording(user_id="other-user")

            from app.services.chunk_service import ChunkService

            service = ChunkService()
            service._client = mock_client  # type: ignore[assignment]

            mock_file = MagicMock(spec=UploadFile)
            mock_file.read = AsyncMock(return_value=b"audio data")

            with patch.object(service, "get_session", return_value=recording_data):
                with pytest.raises(HTTPException) as exc_info:
                    await service.upload_chunk(
                        session_id=TEST_SESSION_ID,
                        chunk_number=1,
                        file=mock_file,
                        user_id=TEST_USER_ID,
                    )
                assert exc_info.value.status_code == 403

    @pytest.mark.asyncio
    async def test_upload_chunk_idempotent(self, mock_env_vars: None) -> None:
        """Test uploading existing chunk returns existing."""
        with patch("app.services.chunk_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            recording_data = create_mock_recording()
            existing_chunk = create_mock_chunk()

            from app.services.chunk_service import ChunkService

            service = ChunkService()
            service._client = mock_client  # type: ignore[assignment]

            mock_file = MagicMock(spec=UploadFile)
            mock_file.read = AsyncMock(return_value=b"audio data")

            with patch.object(service, "get_session", return_value=recording_data):
                with patch.object(service, "get_chunk_by_number", return_value=existing_chunk):
                    result = await service.upload_chunk(
                        session_id=TEST_SESSION_ID,
                        chunk_number=1,
                        file=mock_file,
                    )
                    assert result == existing_chunk

    @pytest.mark.asyncio
    async def test_upload_chunk_invalid_sequence(self, mock_env_vars: None) -> None:
        """Test uploading chunk with invalid sequence."""
        with patch("app.services.chunk_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            recording_data = create_mock_recording()
            existing_chunks = [create_mock_chunk(chunk_number=1)]

            from app.services.chunk_service import ChunkService

            service = ChunkService()
            service._client = mock_client  # type: ignore[assignment]

            mock_file = MagicMock(spec=UploadFile)
            mock_file.read = AsyncMock(return_value=b"audio data")

            with patch.object(service, "get_session", return_value=recording_data):
                with patch.object(service, "get_chunk_by_number", return_value=None):
                    with patch.object(service, "get_chunks", return_value=existing_chunks):
                        with pytest.raises(HTTPException) as exc_info:
                            await service.upload_chunk(
                                session_id=TEST_SESSION_ID,
                                chunk_number=5,  # Should be 2
                                file=mock_file,
                            )
                        assert exc_info.value.status_code == 400


class TestChunkServiceDeleteSession:
    """Tests for ChunkService.delete_session"""

    def test_delete_session_success(self, mock_env_vars: None) -> None:
        """Test deleting a session."""
        with patch("app.services.chunk_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            recording_data = create_mock_recording()
            chunks = [create_mock_chunk()]

            storage_mock = MagicMock()
            storage_mock.remove.return_value = None
            mock_client.storage.from_.return_value = storage_mock

            table_mock = MagicMock()
            table_mock.delete.return_value = table_mock
            table_mock.eq.return_value = table_mock
            table_mock.execute.return_value = MagicMock(data=[])
            mock_client.table.return_value = table_mock

            from app.services.chunk_service import ChunkService

            service = ChunkService()
            service._client = mock_client  # type: ignore[assignment]

            with patch.object(service, "get_session", return_value=recording_data):
                with patch.object(service, "get_chunks", return_value=chunks):
                    result = service.delete_session(TEST_SESSION_ID)
                    assert result is True

    def test_delete_session_not_found(self, mock_env_vars: None) -> None:
        """Test deleting non-existent session."""
        with patch("app.services.chunk_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            from app.services.chunk_service import ChunkService

            service = ChunkService()
            service._client = mock_client  # type: ignore[assignment]

            with patch.object(service, "get_session", return_value=None):
                with pytest.raises(HTTPException) as exc_info:
                    service.delete_session(TEST_SESSION_ID)
                assert exc_info.value.status_code == 404

    def test_delete_session_unauthorized(self, mock_env_vars: None) -> None:
        """Test deleting session with wrong user."""
        with patch("app.services.chunk_service.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            recording_data = create_mock_recording(user_id="other-user")

            from app.services.chunk_service import ChunkService

            service = ChunkService()
            service._client = mock_client  # type: ignore[assignment]

            with patch.object(service, "get_session", return_value=recording_data):
                with pytest.raises(HTTPException) as exc_info:
                    service.delete_session(TEST_SESSION_ID, user_id=TEST_USER_ID)
                assert exc_info.value.status_code == 403


class TestChunkRepository:
    """Tests for ChunkRepository"""

    def test_get_by_recording_id(self, mock_env_vars: None) -> None:
        """Test getting chunks by recording ID."""
        mock_client = MagicMock()
        chunks = [create_mock_chunk(chunk_number=i) for i in range(1, 4)]

        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.order.return_value = table_mock
        table_mock.limit.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=chunks)
        mock_client.table.return_value = table_mock

        from app.repositories.chunk_repository import ChunkRepository

        repo = ChunkRepository(mock_client)
        result = repo.get_by_recording_id(TEST_RECORDING_ID)
        assert len(result) == 3

    def test_get_by_recording_and_number(self, mock_env_vars: None) -> None:
        """Test getting specific chunk."""
        mock_client = MagicMock()
        chunk_data = create_mock_chunk(chunk_number=2)

        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.maybe_single.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=chunk_data)
        mock_client.table.return_value = table_mock

        from app.repositories.chunk_repository import ChunkRepository

        repo = ChunkRepository(mock_client)
        result = repo.get_by_recording_and_number(TEST_RECORDING_ID, 2)
        assert result is not None
        assert result["chunk_number"] == 2

    def test_get_transcribed_count(self, mock_env_vars: None) -> None:
        """Test getting transcribed chunk count."""
        mock_client = MagicMock()

        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.execute.return_value = MagicMock(count=5)
        mock_client.table.return_value = table_mock

        from app.repositories.chunk_repository import ChunkRepository

        repo = ChunkRepository(mock_client)
        result = repo.get_transcribed_count(TEST_RECORDING_ID)
        assert result == 5

    def test_get_by_status(self, mock_env_vars: None) -> None:
        """Test getting chunks by status."""
        mock_client = MagicMock()
        chunks = [create_mock_chunk(status="queued") for _ in range(3)]

        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.order.return_value = table_mock
        table_mock.limit.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=chunks)
        mock_client.table.return_value = table_mock

        from app.repositories.chunk_repository import ChunkRepository

        repo = ChunkRepository(mock_client)
        result = repo.get_by_status("queued")
        assert len(result) == 3

    def test_update_status(self, mock_env_vars: None) -> None:
        """Test updating chunk status."""
        mock_client = MagicMock()
        updated_chunk = create_mock_chunk(status="transcribed")

        table_mock = MagicMock()
        table_mock.update.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=[updated_chunk])
        mock_client.table.return_value = table_mock

        from app.repositories.chunk_repository import ChunkRepository

        repo = ChunkRepository(mock_client)
        result = repo.update_status(TEST_CHUNK_ID, "transcribed")
        assert result is not None

    def test_update_status_with_error(self, mock_env_vars: None) -> None:
        """Test updating chunk status with error message."""
        mock_client = MagicMock()
        updated_chunk = create_mock_chunk(status="failed")

        table_mock = MagicMock()
        table_mock.update.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=[updated_chunk])
        mock_client.table.return_value = table_mock

        from app.repositories.chunk_repository import ChunkRepository

        repo = ChunkRepository(mock_client)
        result = repo.update_status(TEST_CHUNK_ID, "failed", "Transcription error")
        assert result is not None

    def test_update_transcript(self, mock_env_vars: None) -> None:
        """Test updating chunk transcript."""
        mock_client = MagicMock()
        updated_chunk = create_mock_chunk(status="transcribed")

        table_mock = MagicMock()
        table_mock.update.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=[updated_chunk])
        mock_client.table.return_value = table_mock

        from app.repositories.chunk_repository import ChunkRepository

        repo = ChunkRepository(mock_client)
        result = repo.update_transcript(TEST_CHUNK_ID, "Hello world")
        assert result is not None

    def test_set_transcription_job(self, mock_env_vars: None) -> None:
        """Test setting transcription job ID."""
        mock_client = MagicMock()
        updated_chunk = create_mock_chunk(status="queued")

        table_mock = MagicMock()
        table_mock.update.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=[updated_chunk])
        mock_client.table.return_value = table_mock

        from app.repositories.chunk_repository import ChunkRepository

        repo = ChunkRepository(mock_client)
        result = repo.set_transcription_job(TEST_CHUNK_ID, "job-123")
        assert result is not None
