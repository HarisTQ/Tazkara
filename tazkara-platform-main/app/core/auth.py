"""
Authentication Module - Google OAuth with Supabase
Handles user authentication using Supabase's Google provider
"""

import base64
import hashlib
import secrets
from datetime import datetime
from typing import Any, Dict, Optional


def generate_pkce_pair() -> tuple[str, str]:
    """Generate PKCE code_verifier and code_challenge."""
    # Generate a random code_verifier (43-128 characters)
    code_verifier = secrets.token_urlsafe(32)

    # Create code_challenge using SHA256
    code_challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(code_verifier.encode()).digest())
        .decode()
        .rstrip("=")
    )

    return code_verifier, code_challenge


def get_google_oauth_url(
    supabase_client: Any, redirect_url: str = "http://127.0.0.1:8000/api/auth/callback"
) -> Dict[str, Any]:
    """
    Generate Google OAuth login URL using Supabase.

    Args:
        supabase_client: Supabase client instance
        redirect_url: URL to redirect after Google authentication

    Returns:
        Dict with oauth_url and code_verifier for PKCE flow
    """
    import os
    from urllib.parse import urlencode

    try:
        # Generate our own PKCE pair
        code_verifier, code_challenge = generate_pkce_pair()

        # Build OAuth URL manually to ensure our PKCE is actually used
        # (Supabase library ignores custom code_challenge)
        supabase_url = os.getenv("SUPABASE_URL")
        if not supabase_url:
            raise Exception("SUPABASE_URL not configured")

        params = {
            "provider": "google",
            "redirect_to": redirect_url,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
        }

        oauth_url = f"{supabase_url}/auth/v1/authorize?{urlencode(params)}"

        return {
            "oauth_url": oauth_url,
            "provider": "google",
            "redirect_url": redirect_url,
            "code_verifier": code_verifier,
        }

    except Exception as e:
        raise Exception(f"Failed to generate Google OAuth URL: {str(e)}")


def _safe_get(obj: Any, key: str, default: Any = None) -> Any:
    """Safely get attribute or dict key from object."""
    if hasattr(obj, key):
        return getattr(obj, key)
    elif isinstance(obj, dict):
        return obj.get(key, default)
    return default


def _exchange_auth_code(
    supabase_client: Any, code: str, code_verifier: Optional[str] = None
) -> Any:
    """Exchange authorization code for session using direct HTTP request."""
    import os

    import httpx

    print("Calling exchange_code_for_session via HTTP...", flush=True)
    verifier_debug = code_verifier[:20] if code_verifier else "None"
    print(f"DEBUG: code={code[:20]}..., code_verifier={verifier_debug}...", flush=True)

    supabase_url = os.getenv("SUPABASE_URL")
    if not supabase_url:
        raise Exception("SUPABASE_URL not configured")

    # Make direct HTTP request to Supabase token endpoint
    token_url = f"{supabase_url}/auth/v1/token?grant_type=pkce"

    payload = {
        "auth_code": code,
        "code_verifier": code_verifier,
    }

    apikey = os.getenv("SUPABASE_ANON_KEY") or os.getenv("SUPABASE_KEY") or ""
    headers = {
        "Content-Type": "application/json",
        "apikey": apikey,
    }

    with httpx.Client() as client:
        response = client.post(token_url, json=payload, headers=headers)

        if response.status_code != 200:
            error_detail = response.text
            print(f"DEBUG: Token exchange failed: {error_detail}", flush=True)
            raise Exception(f"Token exchange failed: {error_detail}")

        data = response.json()
        print("Got response from Supabase", flush=True)

        # Create a response object that matches expected format
        class AuthResponse:
            def __init__(self, data: dict):
                self.user = type("User", (), data.get("user", {}))() if data.get("user") else None
                self.session = type("Session", (), data)() if data else None

        return AuthResponse(data)


def _set_session_with_token(
    supabase_client: Any, access_token: str, refresh_token: Optional[str]
) -> Any:
    """Set session with existing tokens."""
    return supabase_client.auth.set_session(access_token, refresh_token)


def _extract_user_from_response(response: Any) -> Any:
    """Extract user from Supabase response."""
    if hasattr(response, "user"):
        return response.user
    elif isinstance(response, dict) and "user" in response:
        return response["user"]
    elif hasattr(response, "__dict__") and "user" in response.__dict__:
        return response.__dict__["user"]

    print(f"DEBUG: Response attributes: {dir(response)}")
    print(f"DEBUG: Response dict (if available): {getattr(response, '__dict__', 'N/A')}")
    raise Exception(
        f"Could not extract user from response. "
        f"Response type: {type(response)}, "
        f"Response: {str(response)[:200]}"
    )


def _extract_session_from_response(response: Any) -> Any:
    """Extract session from Supabase response."""
    if hasattr(response, "session"):
        return response.session
    elif isinstance(response, dict) and "session" in response:
        return response["session"]
    elif hasattr(response, "__dict__") and "session" in response.__dict__:
        return response.__dict__["session"]

    raise Exception(
        f"Could not extract session from response. "
        f"Response type: {type(response)}, "
        f"Response: {str(response)[:200]}"
    )


def _build_auth_response(user: Any, session: Any) -> Dict[str, Any]:
    """Build standardized authentication response."""
    return {
        "user": {
            "id": _safe_get(user, "id"),
            "email": _safe_get(user, "email"),
            "user_metadata": _safe_get(user, "user_metadata", {}),
            "created_at": _safe_get(user, "created_at"),
        },
        "session": {
            "access_token": _safe_get(session, "access_token"),
            "refresh_token": _safe_get(session, "refresh_token"),
            "expires_at": _safe_get(session, "expires_at"),
            "token_type": _safe_get(session, "token_type", "bearer"),
        },
        "authenticated": True,
        "timestamp": datetime.now().isoformat(),
    }


def handle_oauth_callback(
    supabase_client: Any,
    access_token: Optional[str] = None,
    refresh_token: Optional[str] = None,
    code: Optional[str] = None,
    code_verifier: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Handle OAuth callback from Google.

    Args:
        supabase_client: Supabase client instance
        access_token: Access token from OAuth callback
        refresh_token: Refresh token from OAuth callback
        code: Authorization code from OAuth callback
        code_verifier: PKCE code verifier from OAuth initiation

    Returns:
        Dict with user info, session, tokens
    """
    print("=== STARTING OAuth callback handler ===", flush=True)
    print(f"Code: {code[:20] if code else 'None'}...", flush=True)

    try:
        # Get response from Supabase
        if code:
            response = _exchange_auth_code(supabase_client, code, code_verifier)
        elif access_token:
            response = _set_session_with_token(supabase_client, access_token, refresh_token)
        else:
            raise ValueError("Either 'code' or 'access_token' must be provided")

        # Debug logging
        print(f"DEBUG: Response type: {type(response)}", flush=True)
        print(f"DEBUG: Response value: {response}", flush=True)

        if isinstance(response, str):
            raise Exception(f"Unexpected string response from Supabase: {response}")

        # Extract user and session
        user = _extract_user_from_response(response)
        session = _extract_session_from_response(response)

        print(f"DEBUG: User type: {type(user)}, Session type: {type(session)}")

        return _build_auth_response(user, session)

    except Exception as e:
        import traceback

        error_details = traceback.format_exc()
        print(f"ERROR in handle_oauth_callback: {str(e)}")
        print(f"Full traceback:\n{error_details}")
        raise Exception(f"OAuth callback failed: {str(e)}\nTraceback: {error_details}")


def verify_token(supabase_client: Any, access_token: str) -> Dict[str, Any]:
    """
    Verify and decode an access token.

    Args:
        supabase_client: Supabase client instance
        access_token: JWT access token to verify

    Returns:
        Dict with user info if token is valid
    """
    try:
        # Get user from token
        response = supabase_client.auth.get_user(access_token)
        user = response.user if hasattr(response, "user") else response.get("user")

        if not user:
            raise Exception("Invalid or expired token")

        return {
            "valid": True,
            "user": {
                "id": (user.id if hasattr(user, "id") else user.get("id")),
                "email": (user.email if hasattr(user, "email") else user.get("email")),
                "user_metadata": (
                    user.user_metadata
                    if hasattr(user, "user_metadata")
                    else user.get("user_metadata")
                ),
            },
            "timestamp": datetime.now().isoformat(),
        }

    except Exception as e:
        return {"valid": False, "error": str(e), "timestamp": datetime.now().isoformat()}


def get_user_info(supabase_client: Any, access_token: str) -> Dict[str, Any]:
    """
    Get current user information from auth.users and public.profiles.

    Args:
        supabase_client: Supabase client instance
        access_token: JWT access token

    Returns:
        Dict with complete user information
    """
    try:
        # 1. Get the base user from the token
        auth_response = supabase_client.auth.get_user(access_token)
        auth_user = (
            auth_response.user if hasattr(auth_response, "user") else auth_response.get("user")
        )

        if not auth_user:
            raise Exception("User not found or token expired")

        user_id = _safe_get(auth_user, "id")
        user_email = _safe_get(auth_user, "email")
        user_metadata = _safe_get(auth_user, "user_metadata", {})

        # 2. Try to get the user's profile from the profiles table
        profile_data = {}
        try:
            profile_response = (
                supabase_client.table("profiles")
                .select("*")
                .eq("id", user_id)
                .maybe_single()
                .execute()
            )
            if profile_response.data:
                profile_data = profile_response.data
        except Exception as profile_error:
            # Profile doesn't exist yet - that's okay for new users
            print(f"Profile not found for user {user_id}: {profile_error}")

        # 3. If no profile exists, create one from user_metadata
        if not profile_data and user_id:
            try:
                new_profile = {
                    "id": user_id,
                    "display_name": user_metadata.get("full_name") or user_metadata.get("name"),
                    "avatar_url": user_metadata.get("avatar_url") or user_metadata.get("picture"),
                }
                create_response = supabase_client.table("profiles").upsert(new_profile).execute()
                if create_response.data:
                    profile_data = create_response.data[0]
                    print(f"Created profile for user {user_id}")
            except Exception as create_error:
                # Failed to create profile - continue without it
                print(f"Failed to create profile for user {user_id}: {create_error}")

        # 4. Merge the information
        # Prioritize profile data over auth metadata
        user_info = {
            "id": user_id,
            "email": user_email,
            "display_name": (
                profile_data.get("display_name")
                or user_metadata.get("full_name")
                or user_metadata.get("name")
            ),
            "avatar_url": (
                profile_data.get("avatar_url")
                or user_metadata.get("avatar_url")
                or user_metadata.get("picture")
            ),
            "created_at": _safe_get(auth_user, "created_at"),
            "updated_at": profile_data.get("updated_at"),
            "last_sign_in_at": _safe_get(auth_user, "last_sign_in_at"),
            "user_metadata": user_metadata,
        }
        return user_info

    except Exception as e:
        raise Exception(f"Failed to get user info: {str(e)}")


def update_user_info(
    supabase_client: Any, access_token: str, user_data: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Update user information dynamically.
    - display_name, avatar_url: updated in public.profiles table
    - email: updated in auth.users via Supabase Auth API

    Args:
        supabase_client: Supabase client instance
        access_token: JWT access token
        user_data: Dict with fields to update (display_name, avatar_url, email)

    Returns:
        Dict with updated user information
    """
    try:
        # 1. Get user from token to ensure they are valid
        auth_response = supabase_client.auth.get_user(access_token)
        auth_user = (
            auth_response.user if hasattr(auth_response, "user") else auth_response.get("user")
        )
        if not auth_user:
            raise Exception("Invalid or expired token")

        user_id = _safe_get(auth_user, "id")
        metadata = user_data.get("user_metadata", {})

        # 2. Handle email update via Supabase Admin API (direct change, no confirmation)
        new_email = metadata.get("email")
        if new_email:
            import os

            import httpx

            # Use Admin API to directly update email without confirmation
            supabase_url = os.getenv("SUPABASE_URL")
            service_key = os.getenv("SUPABASE_SERVICE_KEY") or os.getenv("SUPABASE_KEY")

            if supabase_url and service_key:
                admin_url = f"{supabase_url}/auth/v1/admin/users/{user_id}"
                headers = {
                    "apikey": service_key,
                    "Authorization": f"Bearer {service_key}",
                    "Content-Type": "application/json",
                }
                with httpx.Client() as client:
                    response = client.put(
                        admin_url,
                        json={"email": new_email, "email_confirm": True},
                        headers=headers,
                    )
                    if response.status_code not in (200, 201):
                        raise Exception(f"Failed to update email: {response.text}")

        # 3. Prepare the data for the 'profiles' table
        profile_update_data: Dict[str, Any] = {}

        if "display_name" in metadata and metadata["display_name"] is not None:
            profile_update_data["display_name"] = metadata["display_name"]
        if "avatar_url" in metadata and metadata["avatar_url"] is not None:
            profile_update_data["avatar_url"] = metadata["avatar_url"]

        # 4. Update profiles table if there's profile data
        if profile_update_data:
            profile_update_data["updated_at"] = datetime.now().isoformat()

            existing_profile = (
                supabase_client.table("profiles")
                .select("*")
                .eq("id", user_id)
                .maybe_single()
                .execute()
            )

            if existing_profile.data:
                supabase_client.table("profiles").update(profile_update_data).eq(
                    "id", user_id
                ).execute()
            else:
                profile_update_data["id"] = user_id
                supabase_client.table("profiles").insert(profile_update_data).execute()

        # 5. Return the complete user info
        return get_user_info(supabase_client, access_token)

    except Exception as e:
        raise Exception(f"Failed to update user info: {str(e)}")


def sign_out(supabase_client: Any, access_token: str) -> Dict[str, Any]:
    """
    Sign out user and invalidate their session.

    Args:
        supabase_client: Supabase client instance
        access_token: JWT access token to invalidate

    Returns:
        Dict with success status
    """
    try:
        # Supabase sign_out() doesn't take parameters - it uses the current session
        # We need to set the session first, then sign out
        supabase_client.auth.set_session(access_token, access_token)
        supabase_client.auth.sign_out()

        return {
            "success": True,
            "message": "Successfully signed out",
            "timestamp": datetime.now().isoformat(),
        }

    except Exception as e:
        raise Exception(f"Sign out failed: {str(e)}")


def refresh_session(supabase_client: Any, refresh_token: str) -> Dict[str, Any]:
    """
    Refresh an expired session using refresh token.

    Args:
        supabase_client: Supabase client instance
        refresh_token: Refresh token from previous session

    Returns:
        Dict with new access token and session info
    """
    try:
        response = supabase_client.auth.refresh_session(refresh_token)
        session = response.session if hasattr(response, "session") else response.get("session")

        return {
            "access_token": (
                session.access_token
                if hasattr(session, "access_token")
                else session.get("access_token")
            ),
            "refresh_token": (
                session.refresh_token
                if hasattr(session, "refresh_token")
                else session.get("refresh_token")
            ),
            "expires_at": (
                session.expires_at if hasattr(session, "expires_at") else session.get("expires_at")
            ),
            "token_type": (
                session.token_type
                if hasattr(session, "token_type")
                else session.get("token_type", "bearer")
            ),
            "timestamp": datetime.now().isoformat(),
        }

    except Exception as e:
        raise Exception(f"Session refresh failed: {str(e)}")
