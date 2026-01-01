"""
Tests for src/routes/auth.py - Authentication Endpoints.
"""

from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient


class TestAuthLoginEndpoint:
    """Test the /api/auth/login endpoint."""

    def test_login_returns_oauth_url(self, mock_env_vars: None) -> None:
        """Test that login endpoint returns OAuth URL."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.auth_service.auth_service.initiate_login") as mock_initiate:
                mock_initiate.return_value = {
                    "oauth_url": "https://accounts.google.com/oauth",
                    "provider": "google",
                    "state": "test-state",
                }

                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.get("/api/auth/login")

                    assert response.status_code == 200
                    data = response.json()
                    assert "oauth_url" in data

    def test_login_with_custom_redirect_url(self, mock_env_vars: None) -> None:
        """Test that login accepts custom redirect URL."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.auth_service.auth_service.initiate_login") as mock_initiate:
                mock_initiate.return_value = {
                    "oauth_url": "https://accounts.google.com/oauth",
                    "provider": "google",
                    "state": "test-state",
                }

                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.get(
                        "/api/auth/login",
                        params={"redirect_url": "https://myapp.com/callback"},
                    )

                    assert response.status_code == 200
                    mock_initiate.assert_called_once()
                    call_args = mock_initiate.call_args
                    assert call_args[0][0] == "https://myapp.com/callback"

    def test_login_handles_error(self, mock_env_vars: None) -> None:
        """Test that login handles errors gracefully."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.auth_service.auth_service.initiate_login") as mock_initiate:
                mock_initiate.side_effect = Exception("OAuth error")

                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.get("/api/auth/login")

                    assert response.status_code == 500
                    assert "OAuth" in response.json()["detail"]


class TestAuthLoginRedirectEndpoint:
    """Test the /api/auth/login/redirect endpoint."""

    def test_login_redirect_redirects_to_oauth(self, mock_env_vars: None) -> None:
        """Test that login/redirect redirects to OAuth URL."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.auth_service.auth_service.initiate_login") as mock_initiate:
                mock_initiate.return_value = {
                    "oauth_url": "https://accounts.google.com/oauth",
                    "provider": "google",
                    "state": "test-state",
                }

                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app, follow_redirects=False) as client:
                    response = client.get("/api/auth/login/redirect")

                    assert response.status_code == 307
                    assert "accounts.google.com" in response.headers["location"]


class TestAuthVerifyEndpoint:
    """Test the /api/auth/verify endpoint."""

    def test_verify_valid_token(self, mock_env_vars: None) -> None:
        """Test that verify returns valid for a valid token."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.auth_service.auth_service.verify_token") as mock_verify:
                mock_verify.return_value = {
                    "valid": True,
                    "user": {"id": "test-user-id", "email": "test@example.com"},
                }

                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.get(
                        "/api/auth/verify",
                        headers={"Authorization": "Bearer test-token"},
                    )

                    assert response.status_code == 200
                    data = response.json()
                    assert data["valid"] is True
                    assert "user" in data

    def test_verify_invalid_token(self, mock_env_vars: None) -> None:
        """Test that verify returns invalid for an invalid token."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.auth_service.auth_service.verify_token") as mock_verify:
                mock_verify.side_effect = Exception("Invalid token")

                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.get(
                        "/api/auth/verify",
                        headers={"Authorization": "Bearer invalid-token"},
                    )

                    assert response.status_code == 200
                    data = response.json()
                    assert data["valid"] is False

    def test_verify_missing_authorization_header(self, mock_env_vars: None) -> None:
        """Test that verify returns 422 when Authorization header is missing."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            from app.core.config import get_supabase_client

            get_supabase_client.cache_clear()

            from app.main import app

            with TestClient(app) as client:
                response = client.get("/api/auth/verify")

                assert response.status_code == 422


class TestAuthUserEndpoint:
    """Test the /api/auth/user endpoints."""

    def test_get_user_returns_user_info(self, mock_env_vars: None) -> None:
        """Test that GET /user returns user information."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.auth_service.auth_service.get_user_info") as mock_get_user:
                mock_get_user.return_value = {
                    "id": "test-user-id",
                    "email": "test@example.com",
                    "display_name": "Test User",
                }

                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.get(
                        "/api/auth/user",
                        headers={"Authorization": "Bearer test-token"},
                    )

                    assert response.status_code == 200
                    data = response.json()
                    assert data["id"] == "test-user-id"
                    assert data["email"] == "test@example.com"

    def test_get_user_unauthorized(self, mock_env_vars: None) -> None:
        """Test that GET /user returns 401 for invalid token."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.auth_service.auth_service.get_user_info") as mock_get_user:
                mock_get_user.side_effect = Exception("Unauthorized")

                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.get(
                        "/api/auth/user",
                        headers={"Authorization": "Bearer invalid-token"},
                    )

                    assert response.status_code == 401

    def test_update_user_with_name(self, mock_env_vars: None) -> None:
        """Test that PATCH /user updates user name."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.auth_service.auth_service.update_user_info") as mock_update:
                mock_update.return_value = {
                    "id": "test-user-id",
                    "display_name": "New Name",
                }

                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.patch(
                        "/api/auth/user",
                        headers={"Authorization": "Bearer test-token"},
                        data={"name": "New Name"},
                    )

                    assert response.status_code == 200
                    mock_update.assert_called_once()

    def test_update_user_no_data(self, mock_env_vars: None) -> None:
        """Test that PATCH /user returns 400 when no data provided."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            from app.core.config import get_supabase_client

            get_supabase_client.cache_clear()

            from app.main import app

            with TestClient(app) as client:
                response = client.patch(
                    "/api/auth/user",
                    headers={"Authorization": "Bearer test-token"},
                )

                assert response.status_code == 400
                assert "No update data" in response.json()["detail"]


class TestAuthLogoutEndpoint:
    """Test the /api/auth/logout endpoint."""

    def test_logout_success(self, mock_env_vars: None) -> None:
        """Test that logout succeeds."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.auth_service.auth_service.sign_out") as mock_sign_out:
                mock_sign_out.return_value = {"success": True}

                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.post(
                        "/api/auth/logout",
                        headers={"Authorization": "Bearer test-token"},
                    )

                    assert response.status_code == 200
                    mock_sign_out.assert_called_once()


class TestAuthRefreshEndpoint:
    """Test the /api/auth/refresh endpoint."""

    def test_refresh_token_success(self, mock_env_vars: None) -> None:
        """Test that refresh token succeeds."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.auth_service.auth_service.refresh_session") as mock_refresh:
                mock_refresh.return_value = {
                    "access_token": "new-access-token",
                    "refresh_token": "new-refresh-token",
                }

                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.post(
                        "/api/auth/refresh",
                        params={"refresh_token": "old-refresh-token"},
                    )

                    assert response.status_code == 200
                    data = response.json()
                    assert "access_token" in data

    def test_refresh_token_invalid(self, mock_env_vars: None) -> None:
        """Test that invalid refresh token returns 401."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.auth_service.auth_service.refresh_session") as mock_refresh:
                mock_refresh.side_effect = Exception("Invalid refresh token")

                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.post(
                        "/api/auth/refresh",
                        params={"refresh_token": "invalid-token"},
                    )

                    assert response.status_code == 401
