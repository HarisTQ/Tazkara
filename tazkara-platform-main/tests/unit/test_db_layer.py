"""
Tests for app/db/ - Database Layer.
"""

from unittest.mock import MagicMock, patch

import pytest


class TestDatabaseSession:
    """Tests for database session management."""

    @patch("app.db.session.create_client")
    @patch.dict(
        "os.environ", {"SUPABASE_URL": "https://test.supabase.co", "SUPABASE_KEY": "test-key"}
    )
    def test_get_supabase_client_creates_client(self, mock_create: MagicMock) -> None:
        """Test that get_supabase_client creates a client."""
        from app.db.session import get_supabase_client, reset_client

        reset_client()  # Clear any cached client

        mock_client = MagicMock()
        mock_create.return_value = mock_client

        client = get_supabase_client()

        assert client == mock_client
        mock_create.assert_called_once_with("https://test.supabase.co", "test-key")

    @patch("app.db.session.create_client")
    @patch.dict(
        "os.environ", {"SUPABASE_URL": "https://test.supabase.co", "SUPABASE_KEY": "test-key"}
    )
    def test_get_supabase_client_returns_singleton(self, mock_create: MagicMock) -> None:
        """Test that get_supabase_client returns the same instance."""
        from app.db.session import get_supabase_client, reset_client

        reset_client()

        mock_client = MagicMock()
        mock_create.return_value = mock_client

        client1 = get_supabase_client()
        client2 = get_supabase_client()

        assert client1 is client2
        mock_create.assert_called_once()

    @patch.dict("os.environ", {"SUPABASE_URL": "", "SUPABASE_KEY": ""}, clear=True)
    def test_get_supabase_client_raises_without_env(self) -> None:
        """Test that get_supabase_client raises without environment variables."""
        from app.db.session import get_supabase_client, reset_client

        reset_client()

        with pytest.raises(ValueError, match="SUPABASE_URL and SUPABASE_KEY"):
            get_supabase_client()

    def test_reset_client(self) -> None:
        """Test that reset_client clears the cached client."""
        from app.db.session import reset_client

        reset_client()
        # After reset, _supabase_client should be None
        from app.db import session

        assert session._supabase_client is None


class TestDatabaseBase:
    """Tests for DatabaseBase class."""

    def test_database_base_init(self) -> None:
        """Test DatabaseBase initialization."""
        from app.db.base import DatabaseBase

        mock_client = MagicMock()
        db = DatabaseBase(mock_client)

        assert db.client == mock_client

    def test_database_base_table(self) -> None:
        """Test DatabaseBase table method."""
        from app.db.base import DatabaseBase

        mock_client = MagicMock()
        mock_table = MagicMock()
        mock_client.table.return_value = mock_table

        db = DatabaseBase(mock_client)
        result = db.table("test_table")

        assert result == mock_table
        mock_client.table.assert_called_once_with("test_table")


class TestInitDb:
    """Tests for database initialization."""

    @patch("app.db.init_db.get_supabase_client")
    def test_init_db_success(self, mock_get_client: MagicMock) -> None:
        """Test successful database initialization."""
        from app.db.init_db import init_db

        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        # Should not raise
        init_db()

        mock_client.auth.get_session.assert_called_once()

    @patch("app.db.init_db.get_supabase_client")
    def test_init_db_connection_error(self, mock_get_client: MagicMock) -> None:
        """Test database initialization with connection error."""
        from app.db.init_db import init_db

        mock_client = MagicMock()
        mock_client.auth.get_session.side_effect = Exception("Connection failed")
        mock_get_client.return_value = mock_client

        with pytest.raises(Exception, match="Connection failed"):
            init_db()

    @patch("app.db.init_db.get_supabase_client")
    def test_check_db_connection_success(self, mock_get_client: MagicMock) -> None:
        """Test successful database connection check."""
        from app.db.init_db import check_db_connection

        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        result = check_db_connection()

        assert result is True

    @patch("app.db.init_db.get_supabase_client")
    def test_check_db_connection_failure(self, mock_get_client: MagicMock) -> None:
        """Test database connection check failure."""
        from app.db.init_db import check_db_connection

        mock_get_client.side_effect = Exception("Connection failed")

        result = check_db_connection()

        assert result is False
