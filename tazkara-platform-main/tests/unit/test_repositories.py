"""
Tests for app/repositories/ - Data Access Repositories.
"""

from unittest.mock import MagicMock

# import pytest


class TestBaseRepository:
    """Tests for BaseRepository class."""

    def test_init(self) -> None:
        """Test BaseRepository initialization."""
        from app.repositories.base import BaseRepository

        mock_client = MagicMock()
        repo = BaseRepository(mock_client, "test_table")

        assert repo.client == mock_client
        assert repo.table_name == "test_table"

    def test_get_by_id_found(self) -> None:
        """Test get_by_id when record is found."""
        from app.repositories.base import BaseRepository

        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.single.return_value = mock_table
        mock_table.execute.return_value = MagicMock(data={"id": "123", "name": "Test"})

        repo = BaseRepository(mock_client, "test_table")
        result = repo.get_by_id("123")

        assert result == {"id": "123", "name": "Test"}

    def test_get_by_id_not_found(self) -> None:
        """Test get_by_id when record is not found."""
        from app.repositories.base import BaseRepository

        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.single.return_value = mock_table
        mock_table.execute.return_value = MagicMock(data=None)

        repo = BaseRepository(mock_client, "test_table")
        result = repo.get_by_id("nonexistent")

        assert result is None

    def test_get_all(self) -> None:
        """Test get_all method."""
        from app.repositories.base import BaseRepository

        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.order.return_value = mock_table
        mock_table.range.return_value = mock_table
        mock_table.execute.return_value = MagicMock(data=[{"id": "1"}, {"id": "2"}])

        repo = BaseRepository(mock_client, "test_table")
        result = repo.get_all(limit=10, offset=0)

        assert len(result) == 2
        mock_table.order.assert_called_once_with("created_at", desc=True)

    def test_get_all_empty(self) -> None:
        """Test get_all when no records exist."""
        from app.repositories.base import BaseRepository

        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.order.return_value = mock_table
        mock_table.range.return_value = mock_table
        mock_table.execute.return_value = MagicMock(data=None)

        repo = BaseRepository(mock_client, "test_table")
        result = repo.get_all()

        assert result == []

    def test_create(self) -> None:
        """Test create method."""
        from app.repositories.base import BaseRepository

        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table
        mock_table.insert.return_value = mock_table
        mock_table.execute.return_value = MagicMock(data=[{"id": "new-123", "name": "New"}])

        repo = BaseRepository(mock_client, "test_table")
        result = repo.create({"name": "New"})

        assert result == {"id": "new-123", "name": "New"}

    def test_create_empty_result(self) -> None:
        """Test create with empty result."""
        from app.repositories.base import BaseRepository

        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table
        mock_table.insert.return_value = mock_table
        mock_table.execute.return_value = MagicMock(data=None)

        repo = BaseRepository(mock_client, "test_table")
        result = repo.create({"name": "New"})

        assert result == {}

    def test_update(self) -> None:
        """Test update method."""
        from app.repositories.base import BaseRepository

        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table
        mock_table.update.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.execute.return_value = MagicMock(data=[{"id": "123", "name": "Updated"}])

        repo = BaseRepository(mock_client, "test_table")
        result = repo.update("123", {"name": "Updated"})

        assert result == {"id": "123", "name": "Updated"}

    def test_update_not_found(self) -> None:
        """Test update when record not found."""
        from app.repositories.base import BaseRepository

        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table
        mock_table.update.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.execute.return_value = MagicMock(data=None)

        repo = BaseRepository(mock_client, "test_table")
        result = repo.update("nonexistent", {"name": "Updated"})

        assert result is None

    def test_delete_success(self) -> None:
        """Test successful delete."""
        from app.repositories.base import BaseRepository

        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table
        mock_table.delete.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.execute.return_value = MagicMock(data=[{"id": "123"}])

        repo = BaseRepository(mock_client, "test_table")
        result = repo.delete("123")

        assert result is True

    def test_delete_not_found(self) -> None:
        """Test delete when record not found."""
        from app.repositories.base import BaseRepository

        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table
        mock_table.delete.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.execute.return_value = MagicMock(data=None)

        repo = BaseRepository(mock_client, "test_table")
        result = repo.delete("nonexistent")

        assert result is False

    def test_exists_true(self) -> None:
        """Test exists when record exists."""
        from app.repositories.base import BaseRepository

        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.single.return_value = mock_table
        mock_table.execute.return_value = MagicMock(data={"id": "123"})

        repo = BaseRepository(mock_client, "test_table")
        result = repo.exists("123")

        assert result is True

    def test_exists_false(self) -> None:
        """Test exists when record doesn't exist."""
        from app.repositories.base import BaseRepository

        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.single.return_value = mock_table
        mock_table.execute.return_value = MagicMock(data=None)

        repo = BaseRepository(mock_client, "test_table")
        result = repo.exists("nonexistent")

        assert result is False


class TestUserRepository:
    """Tests for UserRepository."""

    def test_init(self) -> None:
        """Test UserRepository initialization."""
        from app.repositories.user_repository import UserRepository

        mock_client = MagicMock()
        repo = UserRepository(mock_client)

        assert repo.table_name == "profiles"

    def test_get_by_email(self) -> None:
        """Test get_by_email method."""
        from app.repositories.user_repository import UserRepository

        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.single.return_value = mock_table
        mock_table.execute.return_value = MagicMock(data={"id": "123", "email": "test@example.com"})

        repo = UserRepository(mock_client)
        result = repo.get_by_email("test@example.com")

        assert result is not None
        assert result["email"] == "test@example.com"

    def test_get_by_user_id(self) -> None:
        """Test get_by_user_id method."""
        from app.repositories.user_repository import UserRepository

        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.single.return_value = mock_table
        mock_table.execute.return_value = MagicMock(data={"id": "123", "user_id": "user-123"})

        repo = UserRepository(mock_client)
        result = repo.get_by_user_id("user-123")

        assert result is not None
        assert result["user_id"] == "user-123"

    def test_update_profile(self) -> None:
        """Test update_profile method."""
        from app.repositories.user_repository import UserRepository

        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table
        mock_table.update.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.execute.return_value = MagicMock(
            data=[{"user_id": "user-123", "name": "Updated Name"}]
        )

        repo = UserRepository(mock_client)
        result = repo.update_profile("user-123", {"name": "Updated Name"})

        assert result is not None
        assert result["name"] == "Updated Name"


class TestRecordingRepository:
    """Tests for RecordingRepository."""

    def test_init(self) -> None:
        """Test RecordingRepository initialization."""
        from app.repositories.recording_repository import RecordingRepository

        mock_client = MagicMock()
        repo = RecordingRepository(mock_client)

        assert repo.table_name == "recordings"

    def test_get_by_user(self) -> None:
        """Test get_by_user method."""
        from app.repositories.recording_repository import RecordingRepository

        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.order.return_value = mock_table
        mock_table.range.return_value = mock_table
        mock_table.execute.return_value = MagicMock(data=[{"id": "rec-1", "user_id": "user-123"}])

        repo = RecordingRepository(mock_client)
        result = repo.get_by_user("user-123")

        assert len(result) == 1
        assert result[0]["user_id"] == "user-123"

    def test_get_by_storage_path(self) -> None:
        """Test get_by_storage_path method."""
        from app.repositories.recording_repository import RecordingRepository

        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.single.return_value = mock_table
        mock_table.execute.return_value = MagicMock(
            data={"id": "rec-1", "storage_path": "/path/to/file"}
        )

        repo = RecordingRepository(mock_client)
        result = repo.get_by_storage_path("/path/to/file")

        assert result is not None
        assert result["storage_path"] == "/path/to/file"

    def test_update_status(self) -> None:
        """Test update_status method."""
        from app.repositories.recording_repository import RecordingRepository

        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table
        mock_table.update.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.execute.return_value = MagicMock(data=[{"id": "rec-1", "status": "completed"}])

        repo = RecordingRepository(mock_client)
        result = repo.update_status("rec-1", "completed")

        assert result is not None
        assert result["status"] == "completed"


class TestTranscriptRepository:
    """Tests for TranscriptRepository."""

    def test_init(self) -> None:
        """Test TranscriptRepository initialization."""
        from app.repositories.transcript_repository import TranscriptRepository

        mock_client = MagicMock()
        repo = TranscriptRepository(mock_client)

        assert repo.table_name == "transcriptions"

    def test_get_by_recording(self) -> None:
        """Test get_by_recording method."""
        from app.repositories.transcript_repository import TranscriptRepository

        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.order.return_value = mock_table
        mock_table.limit.return_value = mock_table
        mock_table.execute.return_value = MagicMock(
            data=[{"id": "trans-1", "recording_id": "rec-1"}]
        )

        repo = TranscriptRepository(mock_client)
        result = repo.get_by_recording("rec-1")

        assert result is not None
        assert result["recording_id"] == "rec-1"

    def test_get_by_recording_not_found(self) -> None:
        """Test get_by_recording when not found."""
        from app.repositories.transcript_repository import TranscriptRepository

        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.order.return_value = mock_table
        mock_table.limit.return_value = mock_table
        mock_table.execute.return_value = MagicMock(data=[])

        repo = TranscriptRepository(mock_client)
        result = repo.get_by_recording("nonexistent")

        assert result is None

    def test_get_by_user(self) -> None:
        """Test get_by_user method."""
        from app.repositories.transcript_repository import TranscriptRepository

        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.order.return_value = mock_table
        mock_table.range.return_value = mock_table
        mock_table.execute.return_value = MagicMock(data=[{"id": "trans-1", "user_id": "user-123"}])

        repo = TranscriptRepository(mock_client)
        result = repo.get_by_user("user-123")

        assert len(result) == 1

    def test_upsert_by_recording(self) -> None:
        """Test upsert_by_recording method."""
        from app.repositories.transcript_repository import TranscriptRepository

        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table
        mock_table.upsert.return_value = mock_table
        mock_table.execute.return_value = MagicMock(
            data=[{"id": "trans-1", "recording_id": "rec-1", "transcript": "Test"}]
        )

        repo = TranscriptRepository(mock_client)
        result = repo.upsert_by_recording("rec-1", {"transcript": "Test"})

        assert result["recording_id"] == "rec-1"


class TestHistoryRepository:
    """Tests for HistoryRepository."""

    def test_init(self) -> None:
        """Test HistoryRepository initialization."""
        from app.repositories.history_repository import HistoryRepository

        mock_client = MagicMock()
        repo = HistoryRepository(mock_client)

        assert repo.table_name == "history"

    def test_get_by_user(self) -> None:
        """Test get_by_user method."""
        from app.repositories.history_repository import HistoryRepository

        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.order.return_value = mock_table
        mock_table.range.return_value = mock_table
        mock_table.execute.return_value = MagicMock(data=[{"id": "hist-1", "user_id": "user-123"}])

        repo = HistoryRepository(mock_client)
        result = repo.get_by_user("user-123")

        assert len(result) == 1

    def test_get_by_recording(self) -> None:
        """Test get_by_recording method."""
        from app.repositories.history_repository import HistoryRepository

        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.order.return_value = mock_table
        mock_table.limit.return_value = mock_table
        mock_table.execute.return_value = MagicMock(
            data=[{"id": "hist-1", "recording_id": "rec-1"}]
        )

        repo = HistoryRepository(mock_client)
        result = repo.get_by_recording("rec-1", "user-123")

        assert result is not None
        assert result["recording_id"] == "rec-1"

    def test_get_by_recording_not_found(self) -> None:
        """Test get_by_recording when not found."""
        from app.repositories.history_repository import HistoryRepository

        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.order.return_value = mock_table
        mock_table.limit.return_value = mock_table
        mock_table.execute.return_value = MagicMock(data=[])

        repo = HistoryRepository(mock_client)
        result = repo.get_by_recording("nonexistent", "user-123")

        assert result is None

    def test_get_entry(self) -> None:
        """Test get_entry method."""
        from app.repositories.history_repository import HistoryRepository

        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table
        mock_table.select.return_value = mock_table
        mock_table.eq.return_value = mock_table
        mock_table.single.return_value = mock_table
        mock_table.execute.return_value = MagicMock(data={"id": "hist-1", "user_id": "user-123"})

        repo = HistoryRepository(mock_client)
        result = repo.get_entry("hist-1", "user-123")

        assert result is not None
        assert result["id"] == "hist-1"
