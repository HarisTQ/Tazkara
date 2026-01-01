"""
Authentication service for OAuth and user management.
"""

import logging
import uuid
from typing import Any, Dict, Optional, Tuple

from fastapi import UploadFile

from app.core.config import get_supabase_client
from app.services.storage_service import storage_service

logger = logging.getLogger(__name__)


class AuthService:
    """Service for handling authentication operations."""

    def store_pkce_verifier(
        self, state: str, code_verifier: str, frontend_redirect: Optional[str] = None
    ) -> None:
        """Store PKCE code_verifier and frontend_redirect in database."""
        try:
            client = get_supabase_client()
            data: Dict[str, str] = {"state_id": state, "code_verifier": code_verifier}
            if frontend_redirect:
                data["frontend_redirect"] = frontend_redirect
            client.table("pkce_storage").upsert(data).execute()
        except Exception as e:
            logger.error(f"Failed to store PKCE verifier: {e}")

    def get_pkce_data(self, state: str) -> Tuple[Optional[str], Optional[str]]:
        """Retrieve and delete PKCE data from database."""
        try:
            client = get_supabase_client()
            response = (
                client.table("pkce_storage")
                .select("code_verifier, frontend_redirect")
                .eq("state_id", state)
                .single()
                .execute()
            )

            if response.data:
                client.table("pkce_storage").delete().eq("state_id", state).execute()
                verifier: Optional[str] = response.data.get("code_verifier")
                redirect: Optional[str] = response.data.get("frontend_redirect")
                return verifier, redirect
        except Exception as e:
            logger.error(f"Failed to get PKCE data: {e}")
        return None, None

    def initiate_login(
        self, redirect_url: str, frontend_redirect: Optional[str] = None
    ) -> Dict[str, Any]:
        """Initiate OAuth login flow."""
        from app.core.auth import get_google_oauth_url

        client = get_supabase_client()
        state = str(uuid.uuid4())

        callback_url = f"{redirect_url}?state={state}"
        if frontend_redirect:
            callback_url = f"{callback_url}&frontend_redirect={frontend_redirect}"

        result = get_google_oauth_url(client, callback_url)

        if "code_verifier" in result:
            self.store_pkce_verifier(state, result["code_verifier"], frontend_redirect)

        result["state"] = state
        return result

    def handle_callback(
        self,
        code: Optional[str],
        code_verifier: Optional[str],
        state: Optional[str],
        access_token: Optional[str] = None,
        refresh_token: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Handle OAuth callback."""
        from app.core.auth import handle_oauth_callback

        client = get_supabase_client()

        db_frontend_redirect: Optional[str] = None
        if not code_verifier and code and state:
            code_verifier, db_frontend_redirect = self.get_pkce_data(state)

        result = handle_oauth_callback(
            client,
            code=code,
            code_verifier=code_verifier,
            access_token=access_token,
            refresh_token=refresh_token,
        )

        if db_frontend_redirect:
            result["frontend_redirect"] = db_frontend_redirect

        return result

    def verify_token(self, token: str) -> Dict[str, Any]:
        """Verify access token."""
        from app.core.auth import verify_token

        client = get_supabase_client()
        return verify_token(client, token)

    def get_user_info(self, token: str) -> Dict[str, Any]:
        """Get user information."""
        from app.core.auth import get_user_info

        client = get_supabase_client()
        return get_user_info(client, token)

    async def update_user_info(
        self,
        token: str,
        display_name: Optional[str] = None,
        email: Optional[str] = None,
        avatar_file: Optional[UploadFile] = None,
    ) -> Dict[str, Any]:
        """
        Update user profile dynamically.
        Only the provided fields will be updated.
        - display_name: updates profiles table
        - email: updates auth.users via Supabase Auth
        - avatar_file: updates profiles table
        """
        from app.core.auth import update_user_info

        client = get_supabase_client()
        avatar_url = None

        if avatar_file:
            file_content = await avatar_file.read()
            if avatar_file.filename and avatar_file.content_type:
                avatar_url = storage_service.upload_public_file(
                    file_content=file_content,
                    filename=avatar_file.filename,
                    content_type=avatar_file.content_type,
                    folder="avatars",
                )

        user_data: Dict[str, Any] = {"user_metadata": {}}
        if display_name:
            user_data["user_metadata"]["display_name"] = display_name
        if email:
            user_data["user_metadata"]["email"] = email
        if avatar_url:
            user_data["user_metadata"]["avatar_url"] = avatar_url

        return update_user_info(client, token, user_data)

    def sign_out(self, token: str) -> Dict[str, Any]:
        """Sign out user."""
        from app.core.auth import sign_out

        client = get_supabase_client()
        return sign_out(client, token)

    def refresh_session(self, refresh_token: str) -> Dict[str, Any]:
        """Refresh session using refresh token."""
        from app.core.auth import refresh_session

        client = get_supabase_client()
        return refresh_session(client, refresh_token)

    def get_user_id_from_token(self, authorization: Optional[str]) -> Optional[str]:
        """Extract user ID from authorization header."""
        if not authorization:
            return None

        try:
            token = authorization.replace("Bearer ", "")
            user_info = self.verify_token(token)
            if user_info.get("valid"):
                user_id = user_info.get("user", {}).get("id")
                return str(user_id) if user_id else None
            return None
        except Exception:
            return None


# Singleton instance
auth_service = AuthService()
