"""
Extended tests for src/core/history.py - History Core Functions.
"""

from unittest.mock import MagicMock

import pytest

from app.core.history import (
    _build_history_data,
    create_history_entry,
    create_transcription,
    delete_history_entry,
    get_history_by_recording,
    get_history_entry,
    get_transcription_by_recording,
    get_user_history,
    update_history_with_transcription,
)


class TestGetUserHistory:
    """Test get_user_history function."""

    def test_get_user_history_success(self) -> None:
        """Test getting user history successfully."""
        mock_client = MagicMock()

        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.order.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=[{"id": "hist-1"}, {"id": "hist-2"}])
        mock_client.table.return_value = table_mock

        result = get_user_history(mock_client, "user-123")

        assert len(result) == 2
        assert result[0]["id"] == "hist-1"

    def test_get_user_history_empty(self) -> None:
        """Test getting user history when empty."""
        mock_client = MagicMock()

        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.order.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=[])
        mock_client.table.return_value = table_mock

        result = get_user_history(mock_client, "user-123")

        assert result == []


class TestGetHistoryEntry:
    """Test get_history_entry function."""

    def test_get_history_entry_success(self) -> None:
        """Test getting a history entry successfully."""
        mock_client = MagicMock()

        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.single.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data={"id": "hist-123", "title": "Test Entry"})
        mock_client.table.return_value = table_mock

        result = get_history_entry(mock_client, "hist-123", "user-123")

        assert result is not None
        assert result["id"] == "hist-123"
        assert result["title"] == "Test Entry"

    def test_get_history_entry_not_found(self) -> None:
        """Test getting a history entry that doesn't exist."""
        mock_client = MagicMock()

        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.single.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=None)
        mock_client.table.return_value = table_mock

        result = get_history_entry(mock_client, "unknown", "user-123")

        assert result is None


class TestBuildHistoryData:
    """Test _build_history_data function."""

    def test_build_history_data_minimal(self) -> None:
        """Test building history data with minimal fields."""
        result = _build_history_data("user-123", "rec-123", {})

        assert result["user_id"] == "user-123"
        assert result["recording_id"] == "rec-123"
        assert "interaction_date" in result

    def test_build_history_data_with_optional_fields(self) -> None:
        """Test building history data with optional fields."""
        optional = {
            "title": "Test Title",
            "summary": "Test Summary",
            "full_text": "Full text content",
            "topics": ["topic1", "topic2"],
            "people_mentioned": ["Person A"],
            "categories": ["category1"],
            "location": "Office",
            "action_items": ["Action 1"],
            "key_decisions": ["Decision 1"],
            "sentiment": "positive",
            "metadata": {"key": "value"},
        }

        result = _build_history_data("user-123", "rec-123", optional)

        assert result["title"] == "Test Title"
        assert result["summary"] == "Test Summary"
        assert result["topics"] == ["topic1", "topic2"]
        assert result["metadata"] == {"key": "value"}

    def test_build_history_data_empty_fields_ignored(self) -> None:
        """Test that empty/None optional fields are ignored."""
        optional = {
            "title": None,
            "summary": "",
            "full_text": "Has content",
        }

        result = _build_history_data("user-123", "rec-123", optional)

        assert "title" not in result
        assert "summary" not in result
        assert result["full_text"] == "Has content"


class TestCreateHistoryEntry:
    """Test create_history_entry function."""

    def test_create_history_entry_success(self) -> None:
        """Test creating a history entry successfully."""
        mock_client = MagicMock()

        table_mock = MagicMock()
        table_mock.insert.return_value = table_mock
        table_mock.execute.return_value = MagicMock(
            data=[{"id": "new-hist", "user_id": "user-123", "recording_id": "rec-123"}]
        )
        mock_client.table.return_value = table_mock

        result = create_history_entry(mock_client, "user-123", "rec-123", title="Test Entry")

        assert result["id"] == "new-hist"

    def test_create_history_entry_with_all_fields(self) -> None:
        """Test creating a history entry with all optional fields."""
        mock_client = MagicMock()

        table_mock = MagicMock()
        table_mock.insert.return_value = table_mock
        table_mock.execute.return_value = MagicMock(
            data=[
                {
                    "id": "new-hist",
                    "user_id": "user-123",
                    "recording_id": "rec-123",
                    "title": "Full Entry",
                }
            ]
        )
        mock_client.table.return_value = table_mock

        result = create_history_entry(
            mock_client,
            "user-123",
            "rec-123",
            transcription_id="trans-123",
            title="Full Entry",
            summary="Summary text",
            full_text="Full text",
            people_mentioned=["Alice", "Bob"],
            topics=["topic1"],
            categories=["cat1"],
            interaction_date="2023-12-01",
            location="Home",
            action_items=["Do something"],
            key_decisions=["Decided X"],
            sentiment="neutral",
            metadata={"key": "value"},
        )

        assert result["id"] == "new-hist"

    def test_create_history_entry_failure(self) -> None:
        """Test creating a history entry that fails."""
        mock_client = MagicMock()

        table_mock = MagicMock()
        table_mock.insert.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=[])
        mock_client.table.return_value = table_mock

        with pytest.raises(ValueError, match="Failed to create history entry"):
            create_history_entry(mock_client, "user-123", "rec-123")


class TestDeleteHistoryEntry:
    """Test delete_history_entry function."""

    def test_delete_history_entry_success(self) -> None:
        """Test deleting a history entry successfully."""
        mock_client = MagicMock()

        table_mock = MagicMock()
        table_mock.delete.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=[])
        mock_client.table.return_value = table_mock

        result = delete_history_entry(mock_client, "hist-123", "user-123")

        assert result is True


class TestGetHistoryByRecording:
    """Test get_history_by_recording function."""

    def test_get_history_by_recording_success(self) -> None:
        """Test getting history by recording ID."""
        mock_client = MagicMock()

        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.order.return_value = table_mock
        table_mock.limit.return_value = table_mock
        table_mock.execute.return_value = MagicMock(
            data=[{"id": "hist-123", "recording_id": "rec-123"}]
        )
        mock_client.table.return_value = table_mock

        result = get_history_by_recording(mock_client, "rec-123", "user-123")

        assert result is not None
        assert result["id"] == "hist-123"

    def test_get_history_by_recording_not_found(self) -> None:
        """Test getting history by recording when not found."""
        mock_client = MagicMock()

        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.order.return_value = table_mock
        table_mock.limit.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=[])
        mock_client.table.return_value = table_mock

        result = get_history_by_recording(mock_client, "unknown", "user-123")

        assert result is None


class TestCreateTranscription:
    """Test create_transcription function."""

    def test_create_transcription_success(self) -> None:
        """Test creating a transcription entry."""
        mock_client = MagicMock()

        table_mock = MagicMock()
        table_mock.upsert.return_value = table_mock
        table_mock.execute.return_value = MagicMock(
            data=[
                {
                    "id": "trans-123",
                    "recording_id": "rec-123",
                    "transcript": "Test text",
                }
            ]
        )
        mock_client.table.return_value = table_mock

        result = create_transcription(
            mock_client,
            recording_id="rec-123",
            user_id="user-123",
            transcript="Test text",
            provider="google",
        )

        assert result["id"] == "trans-123"

    def test_create_transcription_with_all_fields(self) -> None:
        """Test creating a transcription with all optional fields."""
        mock_client = MagicMock()

        table_mock = MagicMock()
        table_mock.upsert.return_value = table_mock
        table_mock.execute.return_value = MagicMock(
            data=[{"id": "trans-123", "transcript": "Test", "confidence": 0.95}]
        )
        mock_client.table.return_value = table_mock

        result = create_transcription(
            mock_client,
            recording_id="rec-123",
            user_id="user-123",
            transcript="Test text",
            provider="openai_whisper",
            confidence=0.95,
            language_code="ur-PK",
            detected_language="ur-PK",
            metadata={"model": "whisper-1"},
        )

        assert result["id"] == "trans-123"

    def test_create_transcription_failure(self) -> None:
        """Test creating a transcription that fails."""
        mock_client = MagicMock()

        table_mock = MagicMock()
        table_mock.upsert.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=[])
        mock_client.table.return_value = table_mock

        with pytest.raises(ValueError, match="Failed to create"):
            create_transcription(
                mock_client,
                recording_id="rec-123",
                user_id="user-123",
                transcript="Test",
                provider="google",
            )


class TestGetTranscriptionByRecording:
    """Test get_transcription_by_recording function."""

    def test_get_transcription_by_recording_success(self) -> None:
        """Test getting transcription by recording ID."""
        mock_client = MagicMock()

        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.order.return_value = table_mock
        table_mock.limit.return_value = table_mock
        table_mock.execute.return_value = MagicMock(
            data=[{"id": "trans-123", "transcript": "Test"}]
        )
        mock_client.table.return_value = table_mock

        result = get_transcription_by_recording(mock_client, "rec-123")

        assert result is not None
        assert result["id"] == "trans-123"

    def test_get_transcription_by_recording_not_found(self) -> None:
        """Test getting transcription when not found."""
        mock_client = MagicMock()

        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.order.return_value = table_mock
        table_mock.limit.return_value = table_mock
        table_mock.execute.return_value = MagicMock(data=[])
        mock_client.table.return_value = table_mock

        result = get_transcription_by_recording(mock_client, "unknown")

        assert result is None


class TestUpdateHistoryWithTranscription:
    """Test update_history_with_transcription function."""

    def test_update_existing_history(self) -> None:
        """Test updating an existing history entry with transcription."""
        mock_client = MagicMock()

        # Mock for get_history_by_recording
        select_mock = MagicMock()
        select_mock.select.return_value = select_mock
        select_mock.eq.return_value = select_mock
        select_mock.order.return_value = select_mock
        select_mock.limit.return_value = select_mock
        select_mock.execute.return_value = MagicMock(
            data=[{"id": "hist-123", "recording_id": "rec-123"}]
        )

        # Mock for update
        update_mock = MagicMock()
        update_mock.update.return_value = update_mock
        update_mock.eq.return_value = update_mock
        update_mock.execute.return_value = MagicMock(
            data=[{"id": "hist-123", "transcription_id": "trans-123"}]
        )

        # Return different mocks based on method called
        call_count = [0]

        def table_side_effect(name):
            call_count[0] += 1
            if call_count[0] == 1:
                return select_mock
            return update_mock

        mock_client.table.side_effect = table_side_effect

        result = update_history_with_transcription(
            mock_client,
            recording_id="rec-123",
            user_id="user-123",
            transcription_id="trans-123",
            full_text="Full transcript text",
        )

        assert result is not None
        assert result["id"] == "hist-123"

    def test_create_new_history_when_not_exists(self) -> None:
        """Test creating new history entry when none exists."""
        mock_client = MagicMock()

        # Mock for get_history_by_recording (returns empty)
        select_mock = MagicMock()
        select_mock.select.return_value = select_mock
        select_mock.eq.return_value = select_mock
        select_mock.order.return_value = select_mock
        select_mock.limit.return_value = select_mock
        select_mock.execute.return_value = MagicMock(data=[])

        # Mock for insert (create_history_entry)
        insert_mock = MagicMock()
        insert_mock.insert.return_value = insert_mock
        insert_mock.execute.return_value = MagicMock(
            data=[{"id": "new-hist", "transcription_id": "trans-123"}]
        )

        call_count = [0]

        def table_side_effect(name):
            call_count[0] += 1
            if call_count[0] == 1:
                return select_mock
            return insert_mock

        mock_client.table.side_effect = table_side_effect

        result = update_history_with_transcription(
            mock_client,
            recording_id="rec-123",
            user_id="user-123",
            transcription_id="trans-123",
            full_text="Full text",
        )

        assert result is not None
        assert result["id"] == "new-hist"
