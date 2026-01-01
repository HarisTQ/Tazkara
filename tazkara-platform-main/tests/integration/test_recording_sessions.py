"""
Tests for session-based chunked recording uploads.

Tests the following endpoints:
- POST /recordings/sessions/start
- POST /recordings/sessions/{session_id}/chunks
- POST /recordings/sessions/{session_id}/complete
- GET /recordings/sessions/{session_id}/status
- GET /recordings/sessions/{session_id}/chunks
- DELETE /recordings/sessions/{session_id}
"""

from typing import Any, Dict, Optional
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

# Sample test data
TEST_SESSION_ID = "test-session-id-123"
TEST_RECORDING_ID = "test-recording-id-456"
TEST_CHUNK_ID = "test-chunk-id-789"
TEST_USER_ID = "test-user-id"


def create_session_data(
    session_id: str = TEST_SESSION_ID,
    recording_id: str = TEST_RECORDING_ID,
    status: str = "active",
    user_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Create sample session/recording data."""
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


def create_chunk_data(
    chunk_id: str = TEST_CHUNK_ID,
    recording_id: str = TEST_RECORDING_ID,
    chunk_number: int = 1,
    status: str = "uploaded",
) -> Dict[str, Any]:
    """Create sample chunk data."""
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


class TestStartRecordingSession:
    """Test the POST /recordings/sessions/start endpoint."""

    def test_start_session_success(self, mock_env_vars: None) -> None:
        """Test that starting a session succeeds."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            session_data = create_session_data()

            with patch("app.services.chunk_service.chunk_service.create_session") as mock_create:
                mock_create.return_value = session_data

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = None

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.post("/recordings/sessions/start")

                        assert response.status_code == 200
                        data = response.json()
                        assert "session_id" in data
                        assert "recording_id" in data
                        assert "status" in data

    def test_start_session_with_custom_id(self, mock_env_vars: None) -> None:
        """Test that starting a session with custom ID works."""
        custom_session_id = "custom-session-123"

        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            session_data = create_session_data(session_id=custom_session_id)

            with patch("app.services.chunk_service.chunk_service.create_session") as mock_create:
                mock_create.return_value = session_data

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = None

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.post(
                            "/recordings/sessions/start",
                            data={"session_id": custom_session_id},
                        )

                        assert response.status_code == 200
                        data = response.json()
                        assert data["session_id"] == custom_session_id

    def test_start_session_with_auth(self, mock_env_vars: None) -> None:
        """Test that starting a session with authentication works."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            session_data = create_session_data(user_id=TEST_USER_ID)

            with patch("app.services.chunk_service.chunk_service.create_session") as mock_create:
                mock_create.return_value = session_data

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = TEST_USER_ID

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.post(
                            "/recordings/sessions/start",
                            headers={"Authorization": "Bearer test-token"},
                        )

                        assert response.status_code == 200
                        mock_create.assert_called_once_with(user_id=TEST_USER_ID, session_id=None)

    def test_start_session_error(self, mock_env_vars: None) -> None:
        """Test that starting a session handles errors."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.chunk_service.chunk_service.create_session") as mock_create:
                mock_create.side_effect = Exception("Database error")

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = None

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.post("/recordings/sessions/start")

                        assert response.status_code == 500


class TestUploadChunk:
    """Test the POST /recordings/sessions/{session_id}/chunks endpoint."""

    def test_upload_chunk_success(self, mock_env_vars: None, sample_audio_bytes: bytes) -> None:
        """Test that uploading a chunk succeeds."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            chunk_data = create_chunk_data()

            with patch("app.services.chunk_service.chunk_service.upload_chunk") as mock_upload:
                mock_upload.return_value = chunk_data

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = None

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.post(
                            f"/recordings/sessions/{TEST_SESSION_ID}/chunks",
                            files={"file": ("chunk_0001.m4a", sample_audio_bytes, "audio/m4a")},
                            data={"chunk_number": "1"},
                        )

                        assert response.status_code == 200
                        data = response.json()
                        assert "chunk_id" in data
                        assert "chunk_number" in data
                        assert data["chunk_number"] == 1

    def test_upload_chunk_with_duration(
        self, mock_env_vars: None, sample_audio_bytes: bytes
    ) -> None:
        """Test that uploading a chunk with duration works."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            chunk_data = create_chunk_data()
            chunk_data["duration_ms"] = 5000

            with patch("app.services.chunk_service.chunk_service.upload_chunk") as mock_upload:
                mock_upload.return_value = chunk_data

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = None

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.post(
                            f"/recordings/sessions/{TEST_SESSION_ID}/chunks",
                            files={"file": ("chunk_0001.m4a", sample_audio_bytes, "audio/m4a")},
                            data={"chunk_number": "1", "duration_ms": "5000"},
                        )

                        assert response.status_code == 200
                        data = response.json()
                        assert data["duration_ms"] == 5000

    def test_upload_chunk_invalid_file_type(self, mock_env_vars: None) -> None:
        """Test that uploading non-audio files fails."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch(
                "app.services.auth_service.auth_service.get_user_id_from_token"
            ) as mock_get_user:
                mock_get_user.return_value = None

                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.post(
                        f"/recordings/sessions/{TEST_SESSION_ID}/chunks",
                        files={"file": ("test.txt", b"not audio", "text/plain")},
                        data={"chunk_number": "1"},
                    )

                    assert response.status_code == 400
                    assert "audio" in response.json()["detail"].lower()

    def test_upload_chunk_session_not_found(
        self, mock_env_vars: None, sample_audio_bytes: bytes
    ) -> None:
        """Test that uploading to non-existent session fails."""
        from fastapi import HTTPException

        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.chunk_service.chunk_service.upload_chunk") as mock_upload:
                mock_upload.side_effect = HTTPException(status_code=404, detail="Session not found")

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = None

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.post(
                            "/recordings/sessions/non-existent/chunks",
                            files={"file": ("chunk_0001.m4a", sample_audio_bytes, "audio/m4a")},
                            data={"chunk_number": "1"},
                        )

                        assert response.status_code == 404


class TestCompleteRecordingSession:
    """Test the POST /recordings/sessions/{session_id}/complete endpoint."""

    def test_complete_session_success(self, mock_env_vars: None) -> None:
        """Test that completing a session succeeds."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            session_data = create_session_data(status="completed")
            session_data["total_chunks"] = 5
            session_data["total_duration_ms"] = 25000
            session_data["completed_at"] = "2025-01-15T10:05:00Z"

            with patch(
                "app.services.chunk_service.chunk_service.complete_session"
            ) as mock_complete:
                mock_complete.return_value = session_data

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = None

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.post(f"/recordings/sessions/{TEST_SESSION_ID}/complete")

                        assert response.status_code == 200
                        data = response.json()
                        assert data["status"] == "completed"
                        assert data["total_chunks"] == 5
                        assert "completed_at" in data

    def test_complete_session_not_found(self, mock_env_vars: None) -> None:
        """Test that completing non-existent session fails."""
        from fastapi import HTTPException

        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch(
                "app.services.chunk_service.chunk_service.complete_session"
            ) as mock_complete:
                mock_complete.side_effect = HTTPException(
                    status_code=404, detail="Session not found"
                )

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = None

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.post("/recordings/sessions/non-existent/complete")

                        assert response.status_code == 404

    def test_complete_session_already_completed(self, mock_env_vars: None) -> None:
        """Test that completing already completed session fails."""
        from fastapi import HTTPException

        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch(
                "app.services.chunk_service.chunk_service.complete_session"
            ) as mock_complete:
                mock_complete.side_effect = HTTPException(
                    status_code=400,
                    detail="Session is not active (status: completed)",
                )

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = None

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.post(f"/recordings/sessions/{TEST_SESSION_ID}/complete")

                        assert response.status_code == 400


class TestGetRecordingSessionStatus:
    """Test the GET /recordings/sessions/{session_id}/status endpoint."""

    def test_get_status_success(self, mock_env_vars: None) -> None:
        """Test that getting session status succeeds."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            status_data = {
                "session_id": TEST_SESSION_ID,
                "recording_id": TEST_RECORDING_ID,
                "status": "active",
                "chunks_uploaded": 3,
                "chunks_transcribed": 2,
                "total_chunks": 3,
                "progress": 66,
                "total_duration_ms": 15000,
                "estimated_completion": "1s",
                "created_at": "2025-01-15T10:00:00Z",
                "completed_at": None,
            }

            with patch(
                "app.services.chunk_service.chunk_service.get_session_status"
            ) as mock_status:
                mock_status.return_value = status_data

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = None

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.get(f"/recordings/sessions/{TEST_SESSION_ID}/status")

                        assert response.status_code == 200
                        data = response.json()
                        assert data["session_id"] == TEST_SESSION_ID
                        assert "progress" in data
                        assert "chunks_uploaded" in data
                        assert "chunks_transcribed" in data

    def test_get_status_not_found(self, mock_env_vars: None) -> None:
        """Test that getting status of non-existent session fails."""
        from fastapi import HTTPException

        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch(
                "app.services.chunk_service.chunk_service.get_session_status"
            ) as mock_status:
                mock_status.side_effect = HTTPException(status_code=404, detail="Session not found")

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = None

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.get("/recordings/sessions/non-existent/status")

                        assert response.status_code == 404


class TestGetSessionChunks:
    """Test the GET /recordings/sessions/{session_id}/chunks endpoint."""

    def test_get_chunks_success(self, mock_env_vars: None) -> None:
        """Test that getting session chunks succeeds."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            session_data = create_session_data()
            chunks = [
                create_chunk_data(chunk_id="chunk-1", chunk_number=1),
                create_chunk_data(chunk_id="chunk-2", chunk_number=2),
                create_chunk_data(chunk_id="chunk-3", chunk_number=3),
            ]

            with patch("app.services.chunk_service.chunk_service.get_session") as mock_get_session:
                mock_get_session.return_value = session_data

                with patch(
                    "app.services.chunk_service.chunk_service.get_chunks"
                ) as mock_get_chunks:
                    mock_get_chunks.return_value = chunks

                    with patch(
                        "app.services.auth_service.auth_service.get_user_id_from_token"
                    ) as mock_get_user:
                        mock_get_user.return_value = None

                        from app.core.config import get_supabase_client

                        get_supabase_client.cache_clear()

                        from app.main import app

                        with TestClient(app) as client:
                            response = client.get(f"/recordings/sessions/{TEST_SESSION_ID}/chunks")

                            assert response.status_code == 200
                            data = response.json()
                            assert isinstance(data, list)
                            assert len(data) == 3

    def test_get_chunks_session_not_found(self, mock_env_vars: None) -> None:
        """Test that getting chunks of non-existent session fails."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.chunk_service.chunk_service.get_session") as mock_get_session:
                mock_get_session.return_value = None

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = None

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.get("/recordings/sessions/non-existent/chunks")

                        assert response.status_code == 404

    def test_get_chunks_unauthorized(self, mock_env_vars: None) -> None:
        """Test that getting chunks of another user's session fails."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            session_data = create_session_data(user_id="other-user-id")

            with patch("app.services.chunk_service.chunk_service.get_session") as mock_get_session:
                mock_get_session.return_value = session_data

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = TEST_USER_ID

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.get(
                            f"/recordings/sessions/{TEST_SESSION_ID}/chunks",
                            headers={"Authorization": "Bearer test-token"},
                        )

                        assert response.status_code == 403


class TestDeleteRecordingSession:
    """Test the DELETE /recordings/sessions/{session_id} endpoint."""

    def test_delete_session_success(self, mock_env_vars: None) -> None:
        """Test that deleting a session succeeds."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.chunk_service.chunk_service.delete_session") as mock_delete:
                mock_delete.return_value = True

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = None

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.delete(f"/recordings/sessions/{TEST_SESSION_ID}")

                        assert response.status_code == 200
                        data = response.json()
                        assert data["success"] is True
                        assert data["deleted_session_id"] == TEST_SESSION_ID

    def test_delete_session_not_found(self, mock_env_vars: None) -> None:
        """Test that deleting non-existent session fails."""
        from fastapi import HTTPException

        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.chunk_service.chunk_service.delete_session") as mock_delete:
                mock_delete.side_effect = HTTPException(status_code=404, detail="Session not found")

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = None

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.delete("/recordings/sessions/non-existent")

                        assert response.status_code == 404

    def test_delete_session_unauthorized(self, mock_env_vars: None) -> None:
        """Test that deleting another user's session fails."""
        from fastapi import HTTPException

        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.chunk_service.chunk_service.delete_session") as mock_delete:
                mock_delete.side_effect = HTTPException(status_code=403, detail="Not authorized")

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = TEST_USER_ID

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.delete(
                            f"/recordings/sessions/{TEST_SESSION_ID}",
                            headers={"Authorization": "Bearer test-token"},
                        )

                        assert response.status_code == 403
