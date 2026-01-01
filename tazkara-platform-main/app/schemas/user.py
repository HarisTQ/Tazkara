"""
User-related schemas.
"""

from typing import List, Literal, Optional

from pydantic import BaseModel, Field

# Available transcription providers
TranscriptionProviderType = Literal["openai", "google", "assemblyai", "uplift", "gemini"]


class UserInfo(BaseModel):
    """User information."""

    id: str
    email: Optional[str] = None
    name: Optional[str] = None
    avatar_url: Optional[str] = None


class UserCreate(BaseModel):
    """Create user request."""

    email: str
    password: str
    name: Optional[str] = None


class UserUpdate(BaseModel):
    """Payload for updating user information."""

    name: Optional[str] = None
    avatar_url: Optional[str] = None


class UserResponse(BaseModel):
    """User response."""

    id: str
    email: str
    name: Optional[str] = None
    avatar_url: Optional[str] = None


class TranscriptionSettingsUpdate(BaseModel):
    """Payload for updating user's transcription settings."""

    transcription_provider: Optional[TranscriptionProviderType] = Field(
        None, description="Transcription provider (openai, google, assemblyai, uplift, gemini)"
    )
    transcription_api_key: Optional[str] = Field(
        None, description="API key for the selected provider"
    )


class TranscriptionSettingsResponse(BaseModel):
    """Response for user's transcription settings."""

    transcription_provider: Optional[str] = None
    has_api_key: bool = False  # Don't expose actual key, just whether it's set
    available_providers: List[str] = []
