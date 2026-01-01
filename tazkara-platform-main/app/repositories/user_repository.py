"""
User data access repository.
"""

from typing import Any, Dict, Optional, cast

from supabase import Client

from app.repositories.base import BaseRepository


class UserRepository(BaseRepository):
    """Repository for user data access."""

    def __init__(self, client: Client):
        super().__init__(client, "profiles")

    def get_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Get user by email."""
        result = self._table().select("*").eq("email", email).single().execute()
        return cast(Optional[Dict[str, Any]], result.data)

    def get_by_user_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get user profile by user ID."""
        result = self._table().select("*").eq("user_id", user_id).single().execute()
        return cast(Optional[Dict[str, Any]], result.data)

    def update_profile(self, user_id: str, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Update user profile."""
        result = self._table().update(data).eq("user_id", user_id).execute()
        return result.data[0] if result.data else None
