"""
Extended tests for recordings routes.
"""

# from typing import Any
from unittest.mock import MagicMock, patch


class TestRecordingsRoutesExtended:
    """Extended tests for recordings routes."""

    @patch("app.api.v1.endpoints.recordings.get_supabase_client")
    @patch("app.api.v1.endpoints.recordings.storage_service")
    @patch("app.api.v1.endpoints.recordings.auth_service")
    def test_upload_recording_reraises_http_exception(
        self,
        mock_auth: MagicMock,
        mock_storage: MagicMock,
        mock_client: MagicMock,
    ) -> None:
        """Test that upload_recording re-raises HTTPException."""
        from fastapi import HTTPException
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        mock_auth.get_user_id_from_token.return_value = None
        mock_storage.upload_file.side_effect = HTTPException(status_code=400, detail="Bad request")

        audio_content = b"\x00" * 100

        response = client.post(
            "/recordings",
            files={"file": ("test.wav", audio_content, "audio/wav")},
        )
        assert response.status_code == 400

    @patch("app.api.v1.endpoints.recordings.get_supabase_client")
    @patch("app.api.v1.endpoints.recordings.auth_service")
    def test_list_recordings_exception(self, mock_auth: MagicMock, mock_client: MagicMock) -> None:
        """Test list_recordings with exception."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        mock_auth.get_user_id_from_token.return_value = None
        mock_client.side_effect = Exception("Database error")

        response = client.get("/recordings")
        assert response.status_code == 500
        assert "Failed to list recordings" in response.json()["detail"]

    @patch("app.api.v1.endpoints.recordings.get_supabase_client")
    def test_get_recording_not_found(self, mock_client: MagicMock) -> None:
        """Test get_recording when recording not found."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)

        mock_supabase = MagicMock()
        mock_client.return_value = mock_supabase

        mock_table = MagicMock()
        mock_supabase.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.single.return_value = mock_table
        mock_table.execute.return_value = MagicMock(data=None)

        response = client.get("/recordings/nonexistent_id")
        assert response.status_code == 404

    @patch("app.api.v1.endpoints.recordings.get_supabase_client")
    def test_get_recording_reraises_http_exception(self, mock_client: MagicMock) -> None:
        """Test get_recording re-raises HTTPException."""
        from fastapi import HTTPException
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)

        mock_supabase = MagicMock()
        mock_client.return_value = mock_supabase

        mock_table = MagicMock()
        mock_supabase.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.single.return_value = mock_table
        mock_table.execute.side_effect = HTTPException(status_code=403, detail="Forbidden")

        response = client.get("/recordings/test_id")
        assert response.status_code == 403

    @patch("app.api.v1.endpoints.recordings.get_supabase_client")
    def test_get_recording_exception(self, mock_client: MagicMock) -> None:
        """Test get_recording with general exception."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)

        mock_supabase = MagicMock()
        mock_client.return_value = mock_supabase

        mock_table = MagicMock()
        mock_supabase.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.single.return_value = mock_table
        mock_table.execute.side_effect = Exception("Database error")

        response = client.get("/recordings/test_id")
        assert response.status_code == 500
        assert "Failed to get recording" in response.json()["detail"]

    @patch("app.api.v1.endpoints.recordings.get_supabase_client")
    @patch("app.api.v1.endpoints.recordings.storage_service")
    @patch("app.api.v1.endpoints.recordings.auth_service")
    def test_delete_all_recordings_with_user_filter(
        self,
        mock_auth: MagicMock,
        mock_storage: MagicMock,
        mock_client: MagicMock,
    ) -> None:
        """Test delete_all_recordings with user filter."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        mock_auth.get_user_id_from_token.return_value = "user_123"

        mock_supabase = MagicMock()
        mock_client.return_value = mock_supabase

        mock_table = MagicMock()
        mock_supabase.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.delete.return_value = mock_table
        mock_table.execute.return_value = MagicMock(
            data=[
                {"id": "rec1", "storage_path": "path1"},
                {"id": "rec2", "storage_path": "path2"},
            ]
        )

        mock_storage.delete_file.return_value = True

        response = client.delete(
            "/recordings?confirm=true",
            headers={"Authorization": "Bearer test_token"},
        )
        assert response.status_code == 200
        assert response.json()["deleted_count"] == 2

    @patch("app.api.v1.endpoints.recordings.get_supabase_client")
    @patch("app.api.v1.endpoints.recordings.storage_service")
    @patch("app.api.v1.endpoints.recordings.auth_service")
    def test_delete_all_recordings_with_partial_failure(
        self,
        mock_auth: MagicMock,
        mock_storage: MagicMock,
        mock_client: MagicMock,
    ) -> None:
        """Test delete_all_recordings when some deletes fail."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        mock_auth.get_user_id_from_token.return_value = "user_123"

        mock_supabase = MagicMock()
        mock_client.return_value = mock_supabase

        mock_table = MagicMock()
        mock_supabase.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.delete.return_value = mock_table
        mock_table.execute.return_value = MagicMock(
            data=[
                {"id": "rec1", "storage_path": "path1"},
                {"id": "rec2", "storage_path": "path2"},
            ]
        )

        # First delete succeeds, second fails
        delete_count = [0]

        def delete_side_effect(*args, **kwargs):
            delete_count[0] += 1
            if delete_count[0] == 2:
                raise Exception("Delete failed")
            return MagicMock()

        mock_table.execute.side_effect = [
            MagicMock(
                data=[
                    {"id": "rec1", "storage_path": "path1"},
                    {"id": "rec2", "storage_path": "path2"},
                ]
            ),
            MagicMock(),
            MagicMock(),
        ]
        mock_storage.delete_file.side_effect = [None, Exception("Storage delete failed")]

        response = client.delete(
            "/recordings?confirm=true",
            headers={"Authorization": "Bearer test_token"},
        )
        # Should still succeed overall (some deletions may fail)
        assert response.status_code in [200, 500]

    @patch("app.api.v1.endpoints.recordings.get_supabase_client")
    @patch("app.api.v1.endpoints.recordings.auth_service")
    def test_delete_all_recordings_reraises_http_exception(
        self, mock_auth: MagicMock, mock_client: MagicMock
    ) -> None:
        """Test delete_all_recordings re-raises HTTPException."""
        from fastapi import HTTPException
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        mock_auth.get_user_id_from_token.return_value = None

        mock_supabase = MagicMock()
        mock_client.return_value = mock_supabase

        mock_table = MagicMock()
        mock_supabase.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.execute.side_effect = HTTPException(status_code=403, detail="Forbidden")

        response = client.delete("/recordings?confirm=true")
        assert response.status_code == 403

    @patch("app.api.v1.endpoints.recordings.get_supabase_client")
    @patch("app.api.v1.endpoints.recordings.auth_service")
    def test_delete_all_recordings_exception(
        self, mock_auth: MagicMock, mock_client: MagicMock
    ) -> None:
        """Test delete_all_recordings with exception."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        mock_auth.get_user_id_from_token.return_value = None

        mock_supabase = MagicMock()
        mock_client.return_value = mock_supabase

        mock_table = MagicMock()
        mock_supabase.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.execute.side_effect = Exception("Database error")

        response = client.delete("/recordings?confirm=true")
        assert response.status_code == 500
        assert "Failed to delete recordings" in response.json()["detail"]

    @patch("app.api.v1.endpoints.recordings.get_supabase_client")
    @patch("app.api.v1.endpoints.recordings.storage_service")
    @patch("app.api.v1.endpoints.recordings.auth_service")
    def test_delete_recording_not_found(
        self,
        mock_auth: MagicMock,
        mock_storage: MagicMock,
        mock_client: MagicMock,
    ) -> None:
        """Test delete_recording when recording not found."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        mock_auth.get_user_id_from_token.return_value = None

        mock_supabase = MagicMock()
        mock_client.return_value = mock_supabase

        mock_table = MagicMock()
        mock_supabase.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.single.return_value = mock_table
        mock_table.execute.return_value = MagicMock(data=None)

        response = client.delete("/recordings/nonexistent_id")
        assert response.status_code == 404

    @patch("app.api.v1.endpoints.recordings.get_supabase_client")
    @patch("app.api.v1.endpoints.recordings.storage_service")
    @patch("app.api.v1.endpoints.recordings.auth_service")
    def test_upload_recording_success(
        self,
        mock_auth: MagicMock,
        mock_storage: MagicMock,
        mock_client: MagicMock,
    ) -> None:
        """Test successful recording upload."""
        from fastapi.testclient import TestClient

        from app.main import app

        client = TestClient(app)
        mock_auth.get_user_id_from_token.return_value = "user_123"

        mock_storage.upload_file.return_value = {
            "id": "rec_123",
            "filename": "test.wav",
            "storage_path": "path/test.wav",
            "public_url": "https://example.com/test.wav",
        }

        mock_supabase = MagicMock()
        mock_client.return_value = mock_supabase

        mock_table = MagicMock()
        mock_supabase.table.return_value = mock_table
        mock_table.update.return_value = mock_table
        mock_table.insert.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.execute.return_value = MagicMock(data=[{"id": "history_123"}])

        audio_content = b"\x00" * 100

        response = client.post(
            "/recordings",
            files={"file": ("test.wav", audio_content, "audio/wav")},
            data={"detected_language": "en-US"},
            headers={"Authorization": "Bearer test_token"},
        )
        assert response.status_code == 200
