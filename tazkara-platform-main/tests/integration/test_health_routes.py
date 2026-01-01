"""
Tests for src/routes/health.py - Health Check Endpoints.
"""

from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient


class TestRootEndpoint:
    """Test the root endpoint."""

    def test_root_returns_hello_world(self, mock_env_vars: None) -> None:
        """Test that root endpoint returns Hello World message."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_get_client.return_value = MagicMock()

            from app.core.config import get_supabase_client

            get_supabase_client.cache_clear()

            from app.main import app

            with TestClient(app) as client:
                response = client.get("/")

                assert response.status_code == 200
                assert response.json() == {"message": "Hello, World!"}


class TestHealthCheckEndpoint:
    """Test the /api/health endpoint."""

    def test_health_check_returns_healthy(self, mock_env_vars: None) -> None:
        """Test that health check returns healthy status."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("os.path.exists", return_value=True):
                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.get("/api/health")

                    assert response.status_code == 200
                    data = response.json()
                    assert data["status"] == "healthy"
                    assert "version" in data
                    assert "python_version" in data
                    assert "timestamp" in data
                    assert "dependencies" in data

    def test_health_check_includes_supabase_status(self, mock_env_vars: None) -> None:
        """Test that health check includes Supabase connection status."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("os.path.exists", return_value=True):
                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.get("/api/health")

                    assert response.status_code == 200
                    data = response.json()
                    assert "supabase" in data["dependencies"]
                    assert data["dependencies"]["supabase"] == "connected"

    def test_health_check_degraded_when_supabase_fails(self, mock_env_vars: None) -> None:
        """Test that health check shows degraded when Supabase connection fails."""
        with patch("app.api.v1.endpoints.health.get_supabase_client") as mock_get_client:
            mock_get_client.side_effect = Exception("Connection failed")

            with patch("os.path.exists", return_value=True):
                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.get("/api/health")

                    assert response.status_code == 200
                    data = response.json()
                    assert data["status"] == "degraded"
                    assert "error" in data["dependencies"]["supabase"]

    def test_health_check_includes_google_cloud_status(self, mock_env_vars: None) -> None:
        """Test that health check includes Google Cloud credentials status."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("os.path.exists", return_value=True):
                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.get("/api/health")

                    assert response.status_code == 200
                    data = response.json()
                    assert "google_cloud_speech" in data["dependencies"]

    def test_health_check_degraded_when_google_credentials_missing(
        self, mock_env_vars: None
    ) -> None:
        """Test that health check shows degraded when Google credentials are missing."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("os.path.exists", return_value=False):
                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.get("/api/health")

                    assert response.status_code == 200
                    data = response.json()
                    assert data["dependencies"]["google_cloud_speech"] == "credentials_missing"
                    assert data["status"] == "degraded"

    def test_health_check_includes_openai_status(self, mock_env_vars: None) -> None:
        """Test that health check includes OpenAI API key status."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("os.path.exists", return_value=True):
                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.get("/api/health")

                    assert response.status_code == 200
                    data = response.json()
                    assert "openai" in data["dependencies"]
                    # OpenAI could be configured or not_configured depending on env
                    assert "openai" in data["dependencies"]


class TestVersionEndpoint:
    """Test the /version endpoint."""

    def test_version_returns_version_info(self, mock_env_vars: None) -> None:
        """Test that version endpoint returns version information."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_get_client.return_value = MagicMock()

            from app.core.config import get_supabase_client

            get_supabase_client.cache_clear()

            from app.main import app

            with TestClient(app) as client:
                response = client.get("/version")

                assert response.status_code == 200
                data = response.json()
                assert "version" in data
                assert "status" in data
                assert data["status"] == "ok"

    def test_version_returns_correct_version_format(self, mock_env_vars: None) -> None:
        """Test that version endpoint returns correct version format."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_get_client.return_value = MagicMock()

            from app.core.config import get_supabase_client

            get_supabase_client.cache_clear()

            from app.main import app

            with TestClient(app) as client:
                response = client.get("/version")

                assert response.status_code == 200
                data = response.json()
                # Version should be a string
                assert isinstance(data["version"], str)
                # Version should not be empty
                assert len(data["version"]) > 0
