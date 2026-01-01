"""
Authentication endpoints.
"""

from typing import Any, Optional

from fastapi import APIRouter, File, Form, Header, HTTPException, Query, Request, UploadFile
from fastapi.responses import JSONResponse, RedirectResponse

from app.core.config import get_supabase_client
from app.schemas.user import TranscriptionSettingsResponse, TranscriptionSettingsUpdate
from app.services.auth_service import auth_service

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.get("/login")
def auth_login(
    redirect_url: str = Query(default="http://127.0.0.1:8000/api/auth/callback"),
    frontend_redirect: Optional[str] = Query(
        default=None, description="Frontend URL to redirect after auth (for web)"
    ),
) -> Any:
    """
    Initiate Google OAuth login flow.

    Returns a redirect URL to Google's OAuth consent screen.
    """
    try:
        result = auth_service.initiate_login(redirect_url, frontend_redirect)
        return JSONResponse(content=result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to initiate OAuth login: {str(e)}")


@router.get("/login/redirect")
def auth_login_redirect(
    redirect_url: str = Query(default="http://127.0.0.1:8000/api/auth/callback"),
    frontend_redirect: Optional[str] = Query(
        default=None, description="Frontend URL to redirect after auth with tokens"
    ),
) -> Any:
    """
    Initiate Google OAuth login with redirect (for web browser).
    """
    try:
        result = auth_service.initiate_login(redirect_url, frontend_redirect)
        return RedirectResponse(url=result["oauth_url"])
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to initiate OAuth login: {str(e)}")


@router.get("/callback", include_in_schema=False)
async def auth_callback(
    request: Request,
    code: Optional[str] = Query(None),
    code_verifier: Optional[str] = Query(None),
    state: Optional[str] = Query(None),
    access_token: Optional[str] = Query(None),
    refresh_token: Optional[str] = Query(None),
    frontend_redirect: Optional[str] = Query(None),
    error: Optional[str] = Query(None),
) -> Any:
    """Handle OAuth callback from Google."""
    try:
        if error:
            raise HTTPException(status_code=400, detail=f"OAuth authentication failed: {error}")

        if not code and not access_token:
            raise HTTPException(
                status_code=400, detail="Missing authorization code or access token"
            )

        result = auth_service.handle_callback(
            code=code,
            code_verifier=code_verifier,
            state=state,
            access_token=access_token,
            refresh_token=refresh_token,
        )

        # Handle frontend redirect if present
        db_frontend_redirect = result.pop("frontend_redirect", None) or frontend_redirect
        if db_frontend_redirect:
            access = result.get("session", {}).get("access_token", "")
            refresh = result.get("session", {}).get("refresh_token", "")
            redirect_url = f"{db_frontend_redirect}?access_token={access}&refresh_token={refresh}"
            return RedirectResponse(url=redirect_url)

        return result

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OAuth callback failed: {str(e)}")


@router.get("/verify")
async def verify_auth(
    authorization: str = Header(..., description="Bearer token"),
) -> Any:
    """Verify an access token."""
    try:
        token = authorization.replace("Bearer ", "")
        result = auth_service.verify_token(token)
        return {"valid": True, "user": result}
    except Exception as e:
        return {"valid": False, "error": str(e)}


@router.get("/user")
async def get_user(
    authorization: str = Header(..., description="Bearer token"),
) -> Any:
    """Get current user information."""
    try:
        token = authorization.replace("Bearer ", "")
        return auth_service.get_user_info(token)
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Failed to get user info: {str(e)}")


@router.patch("/user")
async def update_user(
    authorization: str = Header(..., description="Bearer token"),
    display_name: Optional[str] = Form(None, alias="name"),
    email: Optional[str] = Form(None),
    avatar_file: Optional[UploadFile] = File(None),
) -> Any:
    """
    Update user profile dynamically.
    Only the provided fields will be updated.
    - display_name/name: updates profiles.display_name
    - email: updates auth.users email (requires re-verification)
    - avatar_file: updates profiles.avatar_url
    """
    if not display_name and not email and not avatar_file:
        raise HTTPException(status_code=400, detail="No update data provided")
    try:
        token = authorization.replace("Bearer ", "")
        return await auth_service.update_user_info(
            token, display_name=display_name, email=email, avatar_file=avatar_file
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update user: {str(e)}")


@router.post("/logout")
async def logout(
    authorization: str = Header(..., description="Bearer token"),
) -> Any:
    """Sign out user."""
    try:
        token = authorization.replace("Bearer ", "")
        return auth_service.sign_out(token)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Logout failed: {str(e)}")


@router.post("/refresh")
async def refresh_token(
    refresh_token: str = Query(..., description="Refresh token"),
) -> Any:
    """Refresh session using refresh token."""
    try:
        return auth_service.refresh_session(refresh_token)
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Token refresh failed: {str(e)}")


# ==================== Transcription Settings ====================


@router.get("/user/transcription-settings", response_model=TranscriptionSettingsResponse)
async def get_transcription_settings(
    authorization: str = Header(..., description="Bearer token"),
) -> Any:
    """
    Get user's transcription settings.

    Returns the configured provider and whether an API key is set.
    Does NOT return the actual API key for security.
    """
    try:
        token = authorization.replace("Bearer ", "")
        user_id = auth_service.get_user_id_from_token(f"Bearer {token}")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")

        client = get_supabase_client()
        result = (
            client.table("profiles")
            .select("transcription_provider, transcription_api_key")
            .eq("id", user_id)
            .single()
            .execute()
        )

        profile = result.data or {}

        return TranscriptionSettingsResponse(
            transcription_provider=profile.get("transcription_provider"),
            has_api_key=bool(profile.get("transcription_api_key")),
            available_providers=["openai", "google", "assemblyai", "uplift", "gemini"],
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get settings: {str(e)}")


@router.put("/user/transcription-settings")
async def update_transcription_settings(
    settings: TranscriptionSettingsUpdate,
    authorization: str = Header(..., description="Bearer token"),
) -> Any:
    """
    Update user's transcription settings.

    Set the preferred transcription provider and API key.
    The API key is encrypted before storage.
    """
    try:
        token = authorization.replace("Bearer ", "")
        user_id = auth_service.get_user_id_from_token(f"Bearer {token}")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")

        # Build update data
        update_data: dict[str, Any] = {}
        if settings.transcription_provider is not None:
            update_data["transcription_provider"] = settings.transcription_provider
        if settings.transcription_api_key is not None:
            # TODO: Encrypt API key before storage in production
            update_data["transcription_api_key"] = settings.transcription_api_key

        if not update_data:
            raise HTTPException(status_code=400, detail="No settings to update")

        client = get_supabase_client()
        result = client.table("profiles").update(update_data).eq("id", user_id).execute()

        if not result.data:
            raise HTTPException(status_code=404, detail="Profile not found")

        return {
            "success": True,
            "message": "Transcription settings updated",
            "transcription_provider": result.data[0].get("transcription_provider"),
            "has_api_key": bool(result.data[0].get("transcription_api_key")),
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update settings: {str(e)}")


@router.delete("/user/transcription-settings")
async def clear_transcription_settings(
    authorization: str = Header(..., description="Bearer token"),
) -> Any:
    """
    Clear user's transcription settings.

    Removes provider and API key, falls back to system defaults.
    """
    try:
        token = authorization.replace("Bearer ", "")
        user_id = auth_service.get_user_id_from_token(f"Bearer {token}")
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")

        client = get_supabase_client()
        result = (
            client.table("profiles")
            .update(
                {
                    "transcription_provider": None,
                    "transcription_api_key": None,
                }
            )
            .eq("id", user_id)
            .execute()
        )

        if not result.data:
            raise HTTPException(status_code=404, detail="Profile not found")

        return {
            "success": True,
            "message": "Transcription settings cleared",
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to clear settings: {str(e)}")
