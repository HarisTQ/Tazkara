"""
Extended tests for src/core/auth.py - Authentication Core Functions.
"""

import os
from typing import Any, Dict
from unittest.mock import MagicMock, patch

import pytest

from app.core.auth import (
    _build_auth_response,
    _extract_session_from_response,
    _extract_user_from_response,
    _safe_get,
    get_google_oauth_url,
    get_user_info,
    handle_oauth_callback,
    refresh_session,
    sign_out,
    update_user_info,
    verify_token,
)


class TestSafeGet:
    """Test the _safe_get helper function."""

    def test_safe_get_with_object_attribute(self) -> None:
        """Test getting attribute from object."""
        obj = MagicMock()
        obj.test_attr = "test_value"
        assert _safe_get(obj, "test_attr") == "test_value"

    def test_safe_get_with_dict(self) -> None:
        """Test getting key from dict."""
        data = {"key": "value"}
        assert _safe_get(data, "key") == "value"

    def test_safe_get_missing_key(self) -> None:
        """Test getting missing key with default."""
        data = {"key": "value"}
        assert _safe_get(data, "missing") is None
        assert _safe_get(data, "missing", "default") == "default"

    def test_safe_get_non_dict_non_object(self) -> None:
        """Test getting from non-dict, non-object."""
        assert _safe_get("string", "attr") is None
        assert _safe_get(123, "attr") is None


class TestExtractUserFromResponse:
    """Test _extract_user_from_response function."""

    def test_extract_user_from_response_object(self) -> None:
        """Test extracting user from response with user attribute."""
        response = MagicMock()
        response.user = {"id": "user-123", "email": "test@example.com"}
        result = _extract_user_from_response(response)
        assert result == {"id": "user-123", "email": "test@example.com"}

    def test_extract_user_from_dict_response(self) -> None:
        """Test extracting user from dict response."""
        response = {"user": {"id": "user-123", "email": "test@example.com"}}
        result = _extract_user_from_response(response)
        assert result == {"id": "user-123", "email": "test@example.com"}

    def test_extract_user_from_dict_in_object(self) -> None:
        """Test extracting user from __dict__ attribute."""

        class Response:
            def __init__(self):
                self.user = {"id": "user-123"}

        response = Response()
        result = _extract_user_from_response(response)
        assert result["id"] == "user-123"

    def test_extract_user_not_found(self) -> None:
        """Test exception when user cannot be extracted."""
        response = MagicMock(spec=[])  # No user attribute
        with pytest.raises(Exception, match="Could not extract user"):
            _extract_user_from_response(response)


class TestExtractSessionFromResponse:
    """Test _extract_session_from_response function."""

    def test_extract_session_from_response_object(self) -> None:
        """Test extracting session from response with session attribute."""
        response = MagicMock()
        response.session = {"access_token": "token-123"}
        result = _extract_session_from_response(response)
        assert result == {"access_token": "token-123"}

    def test_extract_session_from_dict(self) -> None:
        """Test extracting session from dict."""
        response = {"session": {"access_token": "token-123"}}
        result = _extract_session_from_response(response)
        assert result == {"access_token": "token-123"}

    def test_extract_session_not_found(self) -> None:
        """Test exception when session cannot be extracted."""
        response = MagicMock(spec=[])
        with pytest.raises(Exception, match="Could not extract session"):
            _extract_session_from_response(response)


class TestBuildAuthResponse:
    """Test _build_auth_response function."""

    def test_build_auth_response_with_objects(self) -> None:
        """Test building auth response with object attributes."""
        user = MagicMock()
        user.id = "user-123"
        user.email = "test@example.com"
        user.user_metadata = {"name": "Test"}
        user.created_at = "2023-01-01"

        session = MagicMock()
        session.access_token = "access-token"
        session.refresh_token = "refresh-token"
        session.expires_at = 1234567890
        session.token_type = "bearer"

        result = _build_auth_response(user, session)

        assert result["user"]["id"] == "user-123"
        assert result["user"]["email"] == "test@example.com"
        assert result["session"]["access_token"] == "access-token"
        assert result["authenticated"] is True
        assert "timestamp" in result

    def test_build_auth_response_with_dicts(self) -> None:
        """Test building auth response with dict data."""
        user = {
            "id": "user-123",
            "email": "test@example.com",
            "user_metadata": {},
            "created_at": "2023-01-01",
        }
        session = {
            "access_token": "token",
            "refresh_token": "refresh",
            "expires_at": 123,
        }

        result = _build_auth_response(user, session)
        assert result["user"]["id"] == "user-123"
        assert result["session"]["access_token"] == "token"


class TestGetGoogleOAuthUrl:
    """Test get_google_oauth_url function."""

    @patch.dict(os.environ, {"SUPABASE_URL": "https://test.supabase.co"})
    def test_get_google_oauth_url_success(self) -> None:
        """Test successful OAuth URL generation."""
        mock_client = MagicMock()

        result = get_google_oauth_url(mock_client)

        assert "oauth_url" in result
        assert "code_verifier" in result
        assert result["provider"] == "google"
        assert "https://test.supabase.co" in result["oauth_url"]

    @patch.dict(os.environ, {"SUPABASE_URL": ""}, clear=True)
    def test_get_google_oauth_url_missing_env(self) -> None:
        """Test OAuth URL generation with missing env var."""
        mock_client = MagicMock()

        with pytest.raises(Exception, match="SUPABASE_URL not configured"):
            get_google_oauth_url(mock_client)


class TestHandleOAuthCallback:
    """Test handle_oauth_callback function."""

    @patch("app.core.auth._exchange_auth_code")
    def test_handle_oauth_callback_with_code(self, mock_exchange: MagicMock) -> None:
        """Test OAuth callback with authorization code."""
        mock_client = MagicMock()

        # Create proper response object
        mock_response = MagicMock()
        mock_response.user = MagicMock(
            id="user-123",
            email="test@example.com",
            user_metadata={},
            created_at="2023-01-01",
        )
        mock_response.session = MagicMock(
            access_token="token",
            refresh_token="refresh",
            expires_at=123,
            token_type="bearer",
        )
        mock_exchange.return_value = mock_response

        result = handle_oauth_callback(mock_client, code="auth-code", code_verifier="verifier")

        assert result["authenticated"] is True
        assert result["user"]["id"] == "user-123"

    @patch("app.core.auth._set_session_with_token")
    def test_handle_oauth_callback_with_access_token(self, mock_set_session: MagicMock) -> None:
        """Test OAuth callback with access token."""
        mock_client = MagicMock()

        mock_response = MagicMock()
        mock_response.user = MagicMock(
            id="user-123",
            email="test@example.com",
            user_metadata={},
            created_at="2023-01-01",
        )
        mock_response.session = MagicMock(
            access_token="token",
            refresh_token="refresh",
            expires_at=123,
            token_type="bearer",
        )
        mock_set_session.return_value = mock_response

        result = handle_oauth_callback(
            mock_client, access_token="access-token", refresh_token="refresh-token"
        )

        assert result["authenticated"] is True

    def test_handle_oauth_callback_no_params(self) -> None:
        """Test OAuth callback with no parameters."""
        mock_client = MagicMock()

        with pytest.raises(Exception, match="OAuth callback failed"):
            handle_oauth_callback(mock_client)

    @patch("app.core.auth._exchange_auth_code")
    def test_handle_oauth_callback_string_response(self, mock_exchange: MagicMock) -> None:
        """Test OAuth callback with unexpected string response."""
        mock_client = MagicMock()
        mock_exchange.return_value = "unexpected string"

        with pytest.raises(Exception, match="Unexpected string response"):
            handle_oauth_callback(mock_client, code="code", code_verifier="verifier")


class TestVerifyToken:
    """Test verify_token function."""

    def test_verify_token_valid(self) -> None:
        """Test verifying a valid token."""
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.user = MagicMock(id="user-123", email="test@example.com", user_metadata={})
        mock_client.auth.get_user.return_value = mock_response

        result = verify_token(mock_client, "valid-token")

        assert result["valid"] is True
        assert result["user"]["id"] == "user-123"

    def test_verify_token_dict_response(self) -> None:
        """Test verifying token with dict response."""
        mock_client = MagicMock()
        mock_client.auth.get_user.return_value = {
            "user": {"id": "user-123", "email": "test@example.com", "user_metadata": {}}
        }

        result = verify_token(mock_client, "valid-token")

        assert result["valid"] is True

    def test_verify_token_no_user(self) -> None:
        """Test verifying token with no user."""
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.user = None
        mock_client.auth.get_user.return_value = mock_response

        result = verify_token(mock_client, "invalid-token")

        assert result["valid"] is False
        assert "error" in result

    def test_verify_token_exception(self) -> None:
        """Test verifying token with exception."""
        mock_client = MagicMock()
        mock_client.auth.get_user.side_effect = Exception("Token error")

        result = verify_token(mock_client, "bad-token")

        assert result["valid"] is False
        assert "error" in result


class TestGetUserInfo:
    """Test get_user_info function."""

    def test_get_user_info_success(self) -> None:
        """Test getting user info successfully."""
        mock_client = MagicMock()

        # Mock auth.get_user response
        mock_auth_response = MagicMock()
        mock_auth_response.user = MagicMock(
            id="user-123",
            email="test@example.com",
            created_at="2023-01-01",
            last_sign_in_at="2023-12-01",
            user_metadata={"name": "Test"},
        )
        mock_client.auth.get_user.return_value = mock_auth_response

        # Mock profile table response
        mock_profile_response = MagicMock()
        mock_profile_response.data = {
            "display_name": "Test User",
            "avatar_url": "https://example.com/avatar.jpg",
            "updated_at": "2023-12-01",
        }

        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.maybe_single.return_value = table_mock
        table_mock.execute.return_value = mock_profile_response
        mock_client.table.return_value = table_mock

        result = get_user_info(mock_client, "token")

        assert result["id"] == "user-123"
        assert result["email"] == "test@example.com"
        assert result["display_name"] == "Test User"

    def test_get_user_info_no_profile(self) -> None:
        """Test getting user info with no profile - creates profile from metadata."""
        mock_client = MagicMock()

        mock_auth_response = MagicMock()
        mock_auth_response.user = MagicMock(
            id="user-123",
            email="test@example.com",
            created_at="2023-01-01",
            last_sign_in_at="2023-12-01",
            user_metadata={"full_name": "New User", "avatar_url": "https://example.com/pic.jpg"},
        )
        mock_client.auth.get_user.return_value = mock_auth_response

        # First call: profile lookup returns None
        mock_profile_response = MagicMock()
        mock_profile_response.data = None

        # Second call: profile upsert returns created profile
        mock_upsert_response = MagicMock()
        mock_upsert_response.data = [
            {
                "id": "user-123",
                "display_name": "New User",
                "avatar_url": "https://example.com/pic.jpg",
            }
        ]

        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.maybe_single.return_value = table_mock
        table_mock.execute.return_value = mock_profile_response
        table_mock.upsert.return_value = table_mock

        # Configure execute to return different responses based on call order
        table_mock.execute.side_effect = [mock_profile_response, mock_upsert_response]

        mock_client.table.return_value = table_mock

        result = get_user_info(mock_client, "token")

        assert result["id"] == "user-123"
        assert result["display_name"] == "New User"

    def test_get_user_info_no_auth_user(self) -> None:
        """Test getting user info with no auth user."""
        mock_client = MagicMock()
        mock_auth_response = MagicMock()
        mock_auth_response.user = None
        mock_client.auth.get_user.return_value = mock_auth_response

        with pytest.raises(Exception, match="User not found or token expired"):
            get_user_info(mock_client, "invalid-token")


class TestUpdateUserInfo:
    """Test update_user_info function."""

    def test_update_user_info_with_name(self) -> None:
        """Test updating user info with name."""
        mock_client = MagicMock()

        mock_auth_response = MagicMock()
        mock_auth_response.user = MagicMock(id="user-123")
        mock_client.auth.get_user.return_value = mock_auth_response

        # Mock profile check (maybe_single chain)
        mock_existing_profile = MagicMock()
        mock_existing_profile.data = {"id": "user-123", "display_name": "Old Name"}

        # Mock update response
        mock_update_response = MagicMock()
        mock_update_response.data = [
            {"id": "user-123", "display_name": "New Name", "updated_at": "2023-12-01"}
        ]

        # Mock get_user_info return (final call)
        mock_profile_response = MagicMock()
        mock_profile_response.data = {"id": "user-123", "display_name": "New Name"}

        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.maybe_single.return_value = table_mock
        table_mock.single.return_value = table_mock
        table_mock.update.return_value = table_mock
        table_mock.execute.side_effect = [
            mock_existing_profile,  # First call: check existing profile
            mock_update_response,  # Second call: update profile
            mock_profile_response,  # Third call: get_user_info
        ]
        mock_client.table.return_value = table_mock

        user_data = {"user_metadata": {"display_name": "New Name"}}
        result = update_user_info(mock_client, "token", user_data)

        assert result["display_name"] == "New Name"

    def test_update_user_info_no_changes(self) -> None:
        """Test updating user info with no changes."""
        mock_client = MagicMock()

        mock_auth_response = MagicMock()
        mock_auth_response.user = MagicMock(
            id="user-123",
            email="test@example.com",
            created_at="2023-01-01",
            last_sign_in_at="2023-12-01",
            user_metadata={},
        )
        mock_client.auth.get_user.return_value = mock_auth_response

        # Mock profile table for get_user_info
        mock_profile_response = MagicMock()
        mock_profile_response.data = {"display_name": "Existing"}

        table_mock = MagicMock()
        table_mock.select.return_value = table_mock
        table_mock.eq.return_value = table_mock
        table_mock.single.return_value = table_mock
        table_mock.execute.return_value = mock_profile_response
        mock_client.table.return_value = table_mock

        user_data: Dict[str, Any] = {"user_metadata": {}}  # Empty metadata
        result = update_user_info(mock_client, "token", user_data)

        # Should return current profile since no updates
        assert "display_name" in result

    def test_update_user_info_invalid_token(self) -> None:
        """Test updating user info with invalid token."""
        mock_client = MagicMock()
        mock_auth_response = MagicMock()
        mock_auth_response.user = None
        mock_client.auth.get_user.return_value = mock_auth_response

        with pytest.raises(Exception, match="Invalid or expired token"):
            update_user_info(mock_client, "bad-token", {})


class TestSignOut:
    """Test sign_out function."""

    def test_sign_out_success(self) -> None:
        """Test successful sign out."""
        mock_client = MagicMock()

        result = sign_out(mock_client, "access-token")

        assert result["success"] is True
        assert result["message"] == "Successfully signed out"
        mock_client.auth.set_session.assert_called_once()
        mock_client.auth.sign_out.assert_called_once()

    def test_sign_out_exception(self) -> None:
        """Test sign out with exception."""
        mock_client = MagicMock()
        mock_client.auth.sign_out.side_effect = Exception("Sign out failed")

        with pytest.raises(Exception, match="Sign out failed"):
            sign_out(mock_client, "token")


class TestRefreshSession:
    """Test refresh_session function."""

    def test_refresh_session_success(self) -> None:
        """Test successful session refresh."""
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.session = MagicMock(
            access_token="new-access",
            refresh_token="new-refresh",
            expires_at=9999999999,
            token_type="bearer",
        )
        mock_client.auth.refresh_session.return_value = mock_response

        result = refresh_session(mock_client, "old-refresh-token")

        assert result["access_token"] == "new-access"
        assert result["refresh_token"] == "new-refresh"
        assert "timestamp" in result

    def test_refresh_session_dict_response(self) -> None:
        """Test session refresh with dict response."""
        mock_client = MagicMock()
        mock_client.auth.refresh_session.return_value = {
            "session": {
                "access_token": "new-access",
                "refresh_token": "new-refresh",
                "expires_at": 9999,
                "token_type": "bearer",
            }
        }

        result = refresh_session(mock_client, "old-refresh")

        assert result["access_token"] == "new-access"

    def test_refresh_session_exception(self) -> None:
        """Test session refresh with exception."""
        mock_client = MagicMock()
        mock_client.auth.refresh_session.side_effect = Exception("Refresh failed")

        with pytest.raises(Exception, match="Session refresh failed"):
            refresh_session(mock_client, "bad-token")
