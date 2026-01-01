"""
AI Provider Service for transcription with fallback support.

This service wraps the transcription orchestrator and provides a simplified
interface for the Celery workers, with automatic fallback between providers.

Usage:
    from app.services.ai_provider_service import AIProviderService

    ai_service = AIProviderService()
    result = ai_service.transcribe(
        provider="openai",
        audio_data=audio_bytes,
    )
"""

import logging
import os
import tempfile
import uuid
from typing import Any, Dict, List, Optional

from app.core.config import settings

logger = logging.getLogger(__name__)

# Provider name mapping (simplified names to orchestrator names)
PROVIDER_MAPPING = {
    "openai": "openai_whisper",
    "google": "google",
    "assemblyai": "assemblyai",
    "uplift": "uplift_ai",
    "gemini": "google",  # Gemini uses Google infrastructure
}

# Default fallback order
DEFAULT_FALLBACK_ORDER = ["openai", "google", "uplift", "assemblyai"]


class AIProviderService:
    """
    Service for transcribing audio using multiple AI providers with fallback.

    Features:
    - Automatic fallback to alternative providers on failure
    - Unified result format across providers
    - Credential management per provider
    """

    def __init__(self) -> None:
        """Initialize the AI provider service."""
        self.credentials = self._load_credentials()

    def _load_credentials(self) -> Dict[str, Dict[str, Any]]:
        """Load credentials for all providers from environment."""
        return {
            "openai": {
                "api_key": settings.OPENAI_API_KEY,
            },
            "google": {
                # Google uses service account file
            },
            "assemblyai": {
                "api_key": os.getenv("ASSEMBLYAI_API_KEY", ""),
            },
            "uplift": {
                "api_key": settings.UPLIFTAI_KEY,
            },
        }

    def get_available_providers(self) -> List[str]:
        """Get list of providers with valid credentials."""
        available = []

        if self.credentials["openai"].get("api_key"):
            available.append("openai")

        # Google is available if credentials file exists
        if os.path.exists("windy-nova-471104-p8-d094fdffa8e8.json"):
            available.append("google")

        if self.credentials["assemblyai"].get("api_key"):
            available.append("assemblyai")

        if self.credentials["uplift"].get("api_key"):
            available.append("uplift")

        return available

    def transcribe(
        self,
        provider: str,
        audio_data: bytes,
        language_code: Optional[str] = None,
        fallback: bool = True,
        api_key: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Transcribe audio data using specified provider.

        Args:
            provider: Primary provider to use (openai, google, uplift, assemblyai)
            audio_data: Audio file bytes
            language_code: Optional language hint
            fallback: Enable fallback to other providers on failure
            api_key: User's API key (optional, uses system default if not provided)

        Returns:
            Dict with:
                - text: Transcription text
                - provider: Provider that succeeded
                - confidence: Confidence score (0-1)
            Or None if all providers fail
        """
        providers_to_try = [provider]

        if fallback:
            # Add fallback providers in order
            for p in DEFAULT_FALLBACK_ORDER:
                if p != provider and p not in providers_to_try:
                    providers_to_try.append(p)

        for p in providers_to_try:
            try:
                result = self._transcribe_with_provider(
                    provider=p,
                    audio_data=audio_data,
                    language_code=language_code,
                    api_key=api_key,  # Pass user's API key
                )
                if result and result.get("text"):
                    return result
            except Exception as e:
                logger.warning(f"Provider {p} failed: {e}")
                continue

        logger.error("All transcription providers failed")
        return None

    def _transcribe_with_provider(
        self,
        provider: str,
        audio_data: bytes,
        language_code: Optional[str] = None,
        api_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Transcribe using a specific provider.

        Args:
            provider: Provider name
            audio_data: Audio bytes
            language_code: Optional language hint
            api_key: User's API key (optional, uses system default if not provided)

        Returns:
            Dict with text, provider, and confidence
        """
        # Map simplified provider name to orchestrator name
        orchestrator_provider = PROVIDER_MAPPING.get(provider, provider)

        # Get credentials for this provider
        # Use user's API key if provided, otherwise fall back to system default
        creds = self.credentials.get(provider, {}).copy()
        if api_key:
            creds["api_key"] = api_key
            logger.info(f"Using user-provided API key for {provider}")

        # Write audio to temp file (required by orchestrator)
        temp_dir = tempfile.gettempdir()
        temp_path = os.path.join(temp_dir, f"chunk_{uuid.uuid4()}.wav")

        try:
            with open(temp_path, "wb") as f:
                f.write(audio_data)

            # Use the transcription orchestrator
            from app.core.transcription_orchestrator import (
                TranscriptionOrchestrator,
                TranscriptionProvider,
            )

            orchestrator = TranscriptionOrchestrator()

            # Convert string to enum
            try:
                provider_enum = TranscriptionProvider(orchestrator_provider)
            except ValueError:
                raise ValueError(f"Unknown provider: {orchestrator_provider}")

            # Transcribe with orchestrator
            result = orchestrator.transcribe(
                file_path=temp_path,
                provider=provider_enum,
                language_code=language_code,
                auto_fallback=False,  # We handle fallback ourselves
                credentials=creds if creds else None,
            )

            return {
                "text": result.transcript,
                "provider": provider,
                "confidence": result.confidence,
                "detected_language": result.detected_language,
            }

        finally:
            # Clean up temp file
            if os.path.exists(temp_path):
                os.remove(temp_path)

    def transcribe_file(
        self,
        provider: str,
        file_path: str,
        language_code: Optional[str] = None,
        fallback: bool = True,
    ) -> Optional[Dict[str, Any]]:
        """
        Transcribe audio file using specified provider.

        Args:
            provider: Primary provider to use
            file_path: Path to audio file
            language_code: Optional language hint
            fallback: Enable fallback

        Returns:
            Dict with text, provider, and confidence
        """
        with open(file_path, "rb") as f:
            audio_data = f.read()

        return self.transcribe(
            provider=provider,
            audio_data=audio_data,
            language_code=language_code,
            fallback=fallback,
        )


# Singleton instance
ai_provider_service = AIProviderService()
