"""
Tests for src/routes/chat.py - Chat Endpoints.
"""

from typing import Any, Dict, List
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient


class TestChatWithHistoryEndpoint:
    """Test the POST /api/chat/{history_id} endpoint."""

    def test_chat_success(self, mock_env_vars: None) -> None:
        """Test that chat endpoint succeeds."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.chat_service.chat_service.chat") as mock_chat:
                mock_chat.return_value = {
                    "history_id": "test-history-id",
                    "user_message": "What was discussed?",
                    "assistant_response": "The meeting covered project updates.",
                }

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = "test-user-id"

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.post(
                            "/api/chat/test-history-id",
                            json={"message": "What was discussed?"},
                            headers={"Authorization": "Bearer test-token"},
                        )

                        assert response.status_code == 200
                        data = response.json()
                        assert "assistant_response" in data

    def test_chat_missing_message(self, mock_env_vars: None) -> None:
        """Test that chat returns 400 when message is missing."""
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
                        "/api/chat/test-history-id",
                        json={},
                        headers={"Authorization": "Bearer test-token"},
                    )

                    assert response.status_code == 400

    def test_chat_empty_message(self, mock_env_vars: None) -> None:
        """Test that chat returns 400 when message is empty."""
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
                        "/api/chat/test-history-id",
                        json={"message": ""},
                        headers={"Authorization": "Bearer test-token"},
                    )

                    assert response.status_code == 400

    def test_chat_transcript_not_found(self, mock_env_vars: None) -> None:
        """Test that chat returns 404 when transcript not found."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.chat_service.chat_service.chat") as mock_chat:
                mock_chat.return_value = {"error": "No transcript found"}

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = "test-user-id"

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.post(
                            "/api/chat/test-history-id",
                            json={"message": "What was discussed?"},
                            headers={"Authorization": "Bearer test-token"},
                        )

                        assert response.status_code == 404

    def test_chat_without_auth(self, mock_env_vars: None) -> None:
        """Test that chat works without authentication."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.chat_service.chat_service.chat") as mock_chat:
                mock_chat.return_value = {
                    "history_id": "test-history-id",
                    "user_message": "What was discussed?",
                    "assistant_response": "The meeting covered project updates.",
                }

                with patch(
                    "app.services.auth_service.auth_service.get_user_id_from_token"
                ) as mock_get_user:
                    mock_get_user.return_value = None

                    from app.core.config import get_supabase_client

                    get_supabase_client.cache_clear()

                    from app.main import app

                    with TestClient(app) as client:
                        response = client.post(
                            "/api/chat/test-history-id",
                            json={"message": "What was discussed?"},
                        )

                        assert response.status_code == 200


class TestGetChatMessagesEndpoint:
    """Test the GET /api/chat/{history_id}/messages endpoint."""

    def test_get_messages_success(
        self, mock_env_vars: None, sample_chat_messages: List[Dict[str, Any]]
    ) -> None:
        """Test that get messages succeeds."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.chat_service.chat_service.get_chat_messages") as mock_get_msgs:
                mock_get_msgs.return_value = sample_chat_messages

                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.get("/api/chat/test-history-id/messages")

                    assert response.status_code == 200
                    data = response.json()
                    assert isinstance(data, list)
                    assert len(data) == 2

    def test_get_messages_empty(self, mock_env_vars: None) -> None:
        """Test that get messages returns empty list when no messages."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch("app.services.chat_service.chat_service.get_chat_messages") as mock_get_msgs:
                mock_get_msgs.return_value = []

                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.get("/api/chat/test-history-id/messages")

                    assert response.status_code == 200
                    data = response.json()
                    assert data == []


class TestDeleteChatMessagesEndpoint:
    """Test the DELETE /api/chat/{history_id}/messages endpoint."""

    def test_delete_messages_success(self, mock_env_vars: None) -> None:
        """Test that delete messages succeeds."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch(
                "app.services.chat_service.chat_service.delete_chat_messages"
            ) as mock_delete:
                mock_delete.return_value = True

                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.delete("/api/chat/test-history-id/messages")

                    assert response.status_code == 200
                    data = response.json()
                    assert data["success"] is True

    def test_delete_messages_error(self, mock_env_vars: None) -> None:
        """Test that delete messages handles errors."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            with patch(
                "app.services.chat_service.chat_service.delete_chat_messages"
            ) as mock_delete:
                mock_delete.side_effect = Exception("Delete failed")

                from app.core.config import get_supabase_client

                get_supabase_client.cache_clear()

                from app.main import app

                with TestClient(app) as client:
                    response = client.delete("/api/chat/test-history-id/messages")

                    assert response.status_code == 500


class TestChatTestEndpoint:
    """Test the GET /api/chat/test endpoint."""

    def test_chat_test_success(self, mock_env_vars: None) -> None:
        """Test that chat test endpoint succeeds."""
        with patch("app.core.config.get_supabase_client") as mock_get_client:
            mock_client = MagicMock()
            mock_get_client.return_value = mock_client

            from app.core.config import get_supabase_client

            get_supabase_client.cache_clear()

            from app.main import app

            with TestClient(app) as client:
                response = client.get("/api/chat/test")

                assert response.status_code == 200
                data = response.json()
                assert data["status"] == "ok"
