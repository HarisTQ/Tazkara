"""
Tests for app/api/ - API Dependencies and Middleware.
"""

from unittest.mock import MagicMock, patch

import pytest
from fastapi import HTTPException


class TestApiDependencies:
    """Tests for API dependencies."""

    @pytest.mark.asyncio
    @patch("app.api.deps.auth_service")
    async def test_get_current_user_id_with_token(self, mock_auth: MagicMock) -> None:
        """Test get_current_user_id with valid token."""
        from app.api.deps import get_current_user_id

        mock_auth.get_user_id_from_token.return_value = "user-123"

        result = await get_current_user_id("Bearer valid-token")

        assert result == "user-123"
        mock_auth.get_user_id_from_token.assert_called_once_with("Bearer valid-token")

    @pytest.mark.asyncio
    async def test_get_current_user_id_without_token(self) -> None:
        """Test get_current_user_id without token returns None."""
        from app.api.deps import get_current_user_id

        result = await get_current_user_id(None)

        assert result is None

    @pytest.mark.asyncio
    @patch("app.api.deps.auth_service")
    async def test_get_current_user_id_invalid_token(self, mock_auth: MagicMock) -> None:
        """Test get_current_user_id with invalid token."""
        from app.api.deps import get_current_user_id

        mock_auth.get_user_id_from_token.return_value = None

        result = await get_current_user_id("Bearer invalid-token")

        assert result is None

    @pytest.mark.asyncio
    @patch("app.api.deps.auth_service")
    async def test_require_auth_success(self, mock_auth: MagicMock) -> None:
        """Test require_auth with valid token."""
        from app.api.deps import require_auth

        mock_auth.get_user_id_from_token.return_value = "user-123"

        result = await require_auth("Bearer valid-token")

        assert result == "user-123"

    @pytest.mark.asyncio
    @patch("app.api.deps.auth_service")
    async def test_require_auth_failure(self, mock_auth: MagicMock) -> None:
        """Test require_auth with invalid token raises 401."""
        from app.api.deps import require_auth

        mock_auth.get_user_id_from_token.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            await require_auth("Bearer invalid-token")

        assert exc_info.value.status_code == 401


class TestMiddleware:
    """Tests for middleware classes."""

    def test_request_timing_middleware_import(self) -> None:
        """Test RequestTimingMiddleware can be imported."""
        from app.api.middleware import RequestTimingMiddleware

        assert RequestTimingMiddleware is not None

    def test_request_logging_middleware_import(self) -> None:
        """Test RequestLoggingMiddleware can be imported."""
        from app.api.middleware import RequestLoggingMiddleware

        assert RequestLoggingMiddleware is not None

    @pytest.mark.asyncio
    async def test_request_timing_middleware_adds_header(self) -> None:
        """Test that RequestTimingMiddleware adds timing header."""
        from app.api.middleware import RequestTimingMiddleware

        # Create a mock app
        async def mock_app(scope, receive, send):
            pass

        middleware = RequestTimingMiddleware(mock_app)

        # Create mock request and response
        mock_request = MagicMock()
        mock_response = MagicMock()
        mock_response.headers = {}

        async def mock_call_next(request):
            return mock_response

        # The dispatch method should add X-Process-Time header
        result = await middleware.dispatch(mock_request, mock_call_next)

        assert "X-Process-Time" in result.headers

    @pytest.mark.asyncio
    async def test_request_logging_middleware(self) -> None:
        """Test RequestLoggingMiddleware processes request."""
        from app.api.middleware import RequestLoggingMiddleware

        async def mock_app(scope, receive, send):
            pass

        middleware = RequestLoggingMiddleware(mock_app)

        mock_request = MagicMock()
        mock_response = MagicMock()

        async def mock_call_next(request):
            return mock_response

        result = await middleware.dispatch(mock_request, mock_call_next)

        assert result == mock_response
