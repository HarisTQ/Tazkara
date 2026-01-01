"""
Transcription service for speech-to-text operations.
"""

import logging
import os
import uuid
from typing import Any, Dict, List, Optional

from app.core.config import get_supabase_client

logger = logging.getLogger(__name__)


class TranscriptionService:
    """Service for handling transcription operations."""

    def transcribe_file(
        self,
        file_path: str,
        language_code: Optional[str] = None,
        alternative_languages: Optional[List[str]] = None,
        auto_detect: bool = False,
        region: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Transcribe audio file using Google Cloud Speech."""
        from app.core.transcribe import detect_language, transcribe

        if auto_detect:
            detected_lang = detect_language(file_path, region=region)
            result = transcribe(file_path, language_code=detected_lang)
        else:
            result = transcribe(
                file_path,
                language_code=language_code,
                alternative_languages=alternative_languages,
            )

        return result

    def transcribe_with_provider(
        self,
        file_path: str,
        provider: Optional[str] = None,
        language_code: Optional[str] = None,
        auto_detect: bool = False,
        auto_fallback: bool = True,
        region: Optional[str] = None,
        credentials: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Transcribe using orchestrator with specified provider."""
        from app.core.transcription_orchestrator import transcribe as orchestrator_transcribe

        return orchestrator_transcribe(
            file_path=file_path,
            provider=provider,
            language_code=language_code,
            auto_detect=auto_detect,
            auto_fallback=auto_fallback,
            region=region,
            credentials=credentials,
        )

    def transcribe_from_bytes(
        self,
        audio_bytes: bytes,
        file_ext: str = "wav",
        **kwargs,
    ) -> Dict[str, Any]:
        """Transcribe from audio bytes."""
        temp_dir = "temp_recordings"
        os.makedirs(temp_dir, exist_ok=True)

        temp_path = f"{temp_dir}/{uuid.uuid4()}.{file_ext}"

        try:
            with open(temp_path, "wb") as f:
                f.write(audio_bytes)

            return self.transcribe_with_provider(file_path=temp_path, **kwargs)
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

    def transcribe_recording(
        self,
        recording_id: str,
        provider: Optional[str] = None,
        language_code: Optional[str] = None,
        credentials: Optional[Dict[str, Any]] = None,
        user_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Transcribe a recording from storage."""
        from app.services.storage_service import storage_service

        client = get_supabase_client()

        # Get recording metadata including status and session_id
        response = (
            client.table("recordings")
            .select(
                "id, filename, storage_path, content_type, detected_language, status, session_id"
            )
            .eq("id", recording_id)
            .single()
            .execute()
        )

        if not response.data:
            raise ValueError(f"Recording {recording_id} not found")

        record = response.data
        storage_path = record.get("storage_path", "")

        # Check if this is a chunked recording that hasn't been merged yet
        # Chunked recordings have storage_path like "sessions/{session_id}" (no file extension)
        if storage_path.startswith("sessions/") and "." not in storage_path.split("/")[-1]:
            status = record.get("status", "")
            session_id = record.get("session_id", "")

            if status == "active":
                raise ValueError(
                    f"Recording session is still active. Please complete the session first "
                    f"by calling POST /recordings/sessions/{session_id}/complete"
                )
            elif status != "completed":
                raise ValueError(
                    f"Recording has invalid storage path. "
                    f"Session may not have been merged properly. "
                    f"Status: {status}, path: {storage_path}"
                )

        # Use detected_language from database if not provided
        if not language_code and record.get("detected_language"):
            language_code = record.get("detected_language")

        # Download audio
        try:
            audio_bytes = storage_service.download_file(storage_path)
        except Exception as e:
            logger.error(f"Failed to download file from {storage_path}: {e}")
            raise ValueError(
                f"Failed to download recording from storage. "
                f"Path: {storage_path}. Error: {str(e)}"
            )

        # Transcribe
        file_ext = record["filename"].rsplit(".", 1)[-1] if "." in record["filename"] else "wav"
        result = self.transcribe_from_bytes(
            audio_bytes=audio_bytes,
            file_ext=file_ext,
            provider=provider,
            language_code=language_code,
            credentials=credentials,
        )

        # Save transcription to database
        if user_id:
            self._save_transcription(
                client=client,
                recording_id=recording_id,
                user_id=user_id,
                result=result,
                provider=provider or "google",
                language_code=language_code,
            )

        return result

    def _save_transcription(
        self,
        client: Any,
        recording_id: str,
        user_id: str,
        result: Dict[str, Any],
        provider: str,
        language_code: Optional[str],
    ) -> None:
        """Save transcription to database and update history."""
        from app.core.history import create_transcription, update_history_with_transcription

        try:
            transcription_entry = create_transcription(
                client=client,
                recording_id=recording_id,
                user_id=user_id,
                transcript=result.get("transcript", ""),
                provider=result.get("provider", provider),
                confidence=result.get("confidence"),
                language_code=language_code,
                detected_language=result.get("detected_language"),
                metadata=result.get("metadata"),
            )

            if transcription_entry and transcription_entry.get("id"):
                update_history_with_transcription(
                    client=client,
                    recording_id=recording_id,
                    user_id=user_id,
                    transcription_id=transcription_entry["id"],
                    full_text=result.get("transcript", ""),
                )
        except Exception as e:
            logger.error(f"Failed to save transcription: {e}")

    def get_supported_languages(self) -> Dict[str, str]:
        """Get supported languages."""
        from app.core.transcribe import SUPPORTED_LANGUAGES

        return SUPPORTED_LANGUAGES

    def get_language_codes(self) -> List[str]:
        """Get all language codes."""
        from app.core.transcribe import get_all_language_codes

        return get_all_language_codes()

    def detect_language(self, file_path: str, region: Optional[str] = None) -> str:
        """Detect language from audio file."""
        from app.core.transcribe import detect_language as _detect_language

        return _detect_language(file_path, region)

    def get_available_providers(self) -> List[str]:
        """Get available transcription providers."""
        from app.core.transcription_orchestrator import get_available_providers

        return get_available_providers()

    def get_provider_info(self, provider: Optional[str] = None) -> Dict[str, Any]:
        """Get provider information."""
        from app.core.transcription_orchestrator import get_provider_info

        return get_provider_info(provider)


# Singleton instance
transcription_service = TranscriptionService()
