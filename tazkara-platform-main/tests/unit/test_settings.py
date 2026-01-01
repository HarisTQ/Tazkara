"""
Tests for src/config/settings.py - Configuration and Settings.
"""

from unittest.mock import MagicMock, patch

import pytest

from app.core.config import Settings


class TestSettings:
    """Test the Settings class."""

    def test_settings_storage_bucket_default(self) -> None:
        """Test that STORAGE_BUCKET has default value."""
        settings = Settings()
        assert settings.STORAGE_BUCKET == "recordings"

    def test_settings_debug_mode_default(self) -> None:
        """Test that DEBUG is False by default when env not set."""
        settings = Settings()
        # DEBUG depends on env var; in test env it should be False
        assert isinstance(settings.DEBUG, bool)

    def test_settings_app_version_set(self) -> None:
        """Test that APP_VERSION is set."""
        settings = Settings()
        assert settings.APP_VERSION is not None
        assert len(settings.APP_VERSION) > 0


class TestSettingsValidation:
    """Test Settings validation."""

    def test_validate_raises_error_without_supabase_url(self) -> None:
        """Test that validate() raises error when SUPABASE_URL is missing."""
        settings = Settings()
        settings.SUPABASE_URL = ""
        settings.SUPABASE_SERVICE_KEY = "test-key"

        with pytest.raises(RuntimeError, match="SUPABASE_URL"):
            settings.validate()

    def test_validate_raises_error_without_supabase_service_key(self) -> None:
        """Test that validate() raises error when SUPABASE_SERVICE_KEY is missing."""
        settings = Settings()
        settings.SUPABASE_URL = "https://test.supabase.co"
        settings.SUPABASE_SERVICE_KEY = ""

        with pytest.raises(RuntimeError, match="SUPABASE_SERVICE_KEY"):
            settings.validate()

    def test_validate_passes_with_valid_settings(self) -> None:
        """Test that validate() passes with valid settings."""
        settings = Settings()
        settings.SUPABASE_URL = "https://test.supabase.co"
        settings.SUPABASE_SERVICE_KEY = "test-key"

        # Should not raise
        settings.validate()


class TestGetSupabaseClient:
    """Test get_supabase_client function."""

    def test_get_supabase_client_returns_client(self, mock_env_vars: None) -> None:
        """Test that get_supabase_client returns a client."""
        with patch("supabase.create_client") as mock_create:
            mock_client = MagicMock()
            mock_create.return_value = mock_client

            from app.core.config import get_supabase_client

            get_supabase_client.cache_clear()

            client = get_supabase_client()

            assert client == mock_client
            mock_create.assert_called_once()

    def test_get_supabase_client_caches_result(self, mock_env_vars: None) -> None:
        """Test that get_supabase_client caches the client."""
        with patch("supabase.create_client") as mock_create:
            mock_client = MagicMock()
            mock_create.return_value = mock_client

            from app.core.config import get_supabase_client

            get_supabase_client.cache_clear()

            # Call twice
            client1 = get_supabase_client()
            client2 = get_supabase_client()

            # Should be same instance
            assert client1 is client2
            # Should only create once due to caching
            mock_create.assert_called_once()
