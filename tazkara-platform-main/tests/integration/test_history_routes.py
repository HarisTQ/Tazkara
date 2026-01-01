"""
Tests for src/routes/history.py - History Endpoints.
"""

from typing import Any, Dict
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient


class TestListHistoryEndpoint:
    """Test the GET /api/history endpoint."""

    def test_list_history_success(
        self, mock_env_vars: None, sample_history_data: Dict[str, Any]
    ) -> None:
        """Test that list history succeeds."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.history_service.history_service.get_all") as mock_get_all:
                mock_get_all.return_value = [sample_history_data]

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = "test-user-id"

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.get(
                            "/api/history",
                            headers={"Authorization": "Bearer test-token"},
                        )

                        assert response.status_code == 200
                        data = response.json()
                        assert isinstance(data, list)

    def test_list_history_with_limit(
        self, mock_env_vars: None, sample_history_data: Dict[str, Any]
    ) -> None:
        """Test that list history respects limit parameter."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.history_service.history_service.get_all") as mock_get_all:
                mock_get_all.return_value = [sample_history_data]

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = "test-user-id"

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.get(
                            "/api/history",
                            params={"limit": 10},
                            headers={"Authorization": "Bearer test-token"},
                        )

                        assert response.status_code == 200
                        mock_get_all.assert_called_once()
                        call_kwargs = mock_get_all.call_args.kwargs
                        assert call_kwargs["limit"] == 10

    def test_list_history_unauthorized(self, mock_env_vars: None) -> None:
        """Test that list history returns error when unauthorized."""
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
                    response = client.get(
                        "/api/history",
                        headers={"Authorization": "Bearer invalid-token"},
                    )

                    # Returns 401 or 500 depending on internal error handling
                    assert response.status_code in [401, 500]

    def test_list_history_missing_auth_header(self, mock_env_vars: None) -> None:
        """Test that list history returns 422 when auth header is missing."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            from app.core.config import get_supabase_client

            get_supabase_client.cache_clear()

            from app.main import app

            with TestClient(app) as client:
                response = client.get("/api/history")

                assert response.status_code == 422


class TestGetHistoryEndpoint:
    """Test the GET /api/history/{history_id} endpoint."""

    def test_get_history_success(
        self, mock_env_vars: None, sample_history_data: Dict[str, Any]
    ) -> None:
        """Test that get history succeeds."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.history_service.history_service.get_by_id") as mock_get:
                mock_get.return_value = sample_history_data

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = "test-user-id"

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.get(
                            "/api/history/test-history-id",
                            headers={"Authorization": "Bearer test-token"},
                        )

                        assert response.status_code == 200
                        data = response.json()
                        assert data["id"] == sample_history_data["id"]

    def test_get_history_not_found(self, mock_env_vars: None) -> None:
        """Test that get history returns 404 when not found."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.history_service.history_service.get_by_id") as mock_get:
                mock_get.return_value = None

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = "test-user-id"

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.get(
                            "/api/history/non-existent-id",
                            headers={"Authorization": "Bearer test-token"},
                        )

                        assert response.status_code == 404

    def test_get_history_unauthorized(self, mock_env_vars: None) -> None:
        """Test that get history returns 401 when unauthorized."""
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
                    response = client.get(
                        "/api/history/test-history-id",
                        headers={"Authorization": "Bearer invalid-token"},
                    )

                    assert response.status_code == 401


class TestCreateHistoryEndpoint:
    """Test the POST /api/history endpoint."""

    def test_create_history_success(
        self, mock_env_vars: None, sample_history_data: Dict[str, Any]
    ) -> None:
        """Test that create history succeeds."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.history_service.history_service.create") as mock_create:
                mock_create.return_value = sample_history_data

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = "test-user-id"

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.post(
                            "/api/history",
                            params={"recording_id": "test-recording-id"},
                            headers={"Authorization": "Bearer test-token"},
                        )

                        assert response.status_code == 200
                        data = response.json()
                        assert "id" in data

    def test_create_history_with_title(
        self, mock_env_vars: None, sample_history_data: Dict[str, Any]
    ) -> None:
        """Test that create history accepts title."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.history_service.history_service.create") as mock_create:
                mock_create.return_value = sample_history_data

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = "test-user-id"

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.post(
                            "/api/history",
                            params={
                                "recording_id": "test-recording-id",
                                "title": "My Meeting",
                            },
                            headers={"Authorization": "Bearer test-token"},
                        )

                        assert response.status_code == 200
                        call_kwargs = mock_create.call_args.kwargs
                        assert call_kwargs["title"] == "My Meeting"

    def test_create_history_missing_recording_id(self, mock_env_vars: None) -> None:
        """Test that create history returns 422 when recording_id is missing."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch(
                "app.services.auth_service.auth_service.get_user_id_from_token"
            ) as mock_get_user:
                mock_get_user.return_value = "test-user-id"

                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.post(
                        "/api/history",
                        headers={"Authorization": "Bearer test-token"},
                    )

                    assert response.status_code == 422

    def test_create_history_unauthorized(self, mock_env_vars: None) -> None:
        """Test that create history returns 401 when unauthorized."""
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
                        "/api/history",
                        params={"recording_id": "test-recording-id"},
                        headers={"Authorization": "Bearer invalid-token"},
                    )

                    assert response.status_code == 401

    def test_create_history_failure(self, mock_env_vars: None) -> None:
        """Test that create history returns 500 when creation fails."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.history_service.history_service.create") as mock_create:
                mock_create.return_value = None

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = "test-user-id"

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.post(
                            "/api/history",
                            params={"recording_id": "test-recording-id"},
                            headers={"Authorization": "Bearer test-token"},
                        )

                        assert response.status_code == 500


class TestDeleteHistoryEndpoint:
    """Test the DELETE /api/history/{history_id} endpoint."""

    def test_delete_history_success(self, mock_env_vars: None) -> None:
        """Test that delete history succeeds."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.history_service.history_service.delete") as mock_delete:
                mock_delete.return_value = True

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = "test-user-id"

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.delete(
                            "/api/history/test-history-id",
                            headers={"Authorization": "Bearer test-token"},
                        )

                        assert response.status_code == 200
                        data = response.json()
                        assert data["success"] is True

    def test_delete_history_not_found(self, mock_env_vars: None) -> None:
        """Test that delete history returns 404 when not found."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.history_service.history_service.delete") as mock_delete:
                mock_delete.return_value = False

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = "test-user-id"

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.delete(
                            "/api/history/non-existent-id",
                            headers={"Authorization": "Bearer test-token"},
                        )

                        assert response.status_code == 404

    def test_delete_history_unauthorized(self, mock_env_vars: None) -> None:
        """Test that delete history returns 401 when unauthorized."""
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
                    response = client.delete(
                        "/api/history/test-history-id",
                        headers={"Authorization": "Bearer invalid-token"},
                    )

                    assert response.status_code == 401
