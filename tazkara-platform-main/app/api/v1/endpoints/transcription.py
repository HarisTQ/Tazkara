"""
Transcription endpoints for speech-to-text.
"""

import os
import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Body, File, Form, Header, HTTPException, Query, UploadFile

from app.services.auth_service import auth_service
from app.services.transcription_service import transcription_service

router = APIRouter(tags=["Transcription"])


@router.get("/api/languages", include_in_schema=False)
async def get_supported_languages() -> Dict[str, str]:
    """Get a list of all supported languages for transcription."""
    return transcription_service.get_supported_languages()


@router.get("/api/languages/codes", include_in_schema=False)
async def get_language_codes() -> Dict[str, List[str]]:
    """Get a simple list of all supported language codes."""
    return {"codes": transcription_service.get_language_codes()}


@router.post("/api/detect-language", include_in_schema=False)
async def detect_audio_language(
    file: UploadFile = File(...),
    region: Optional[str] = Query(None, description="Region hint"),
) -> Dict[str, Any]:
    """Detect the language of an audio file without transcribing."""
    try:
        from app.core.transcribe import get_language_name

        # Save to temp file
        temp_dir = "temp_recordings"
        os.makedirs(temp_dir, exist_ok=True)
        temp_path = f"{temp_dir}/{uuid.uuid4()}.wav"

        with open(temp_path, "wb") as f:
            content = await file.read()
            f.write(content)

        try:
            detected_lang = transcription_service.detect_language(temp_path, region=region)
            lang_name = get_language_name(detected_lang)

            return {
                "detected_language": detected_lang,
                "language_name": lang_name,
            }
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Language detection failed: {str(e)}")


@router.post("/api/transcribe", include_in_schema=False)
async def transcribe_audio(
    file: UploadFile = File(...),
    language_code: Optional[str] = Query(None),
    alternative_languages: Optional[str] = Query(None),
    auto_detect: Optional[bool] = Query(False),
    region: Optional[str] = Query(None),
) -> Dict[str, Any]:
    """Transcribe an audio file with language detection support."""
    try:
        temp_dir = "temp_recordings"
        os.makedirs(temp_dir, exist_ok=True)
        temp_path = f"{temp_dir}/{uuid.uuid4()}.wav"

        with open(temp_path, "wb") as f:
            content = await file.read()
            f.write(content)

        try:
            alt_langs = None
            if alternative_languages:
                alt_langs = [lang.strip() for lang in alternative_languages.split(",")]

            result = transcription_service.transcribe_file(
                file_path=temp_path,
                language_code=language_code,
                alternative_languages=alt_langs,
                auto_detect=auto_detect or False,
                region=region,
            )

            return result

        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Transcription failed: {str(e)}")


@router.post("/api/transcribe/recording/{recording_id}", include_in_schema=False)
async def transcribe_from_storage(
    recording_id: str,
    language_code: Optional[str] = Query(None),
    alternative_languages: Optional[str] = Query(None),
    auto_detect: bool = Query(False),
    region: Optional[str] = Query(None),
    authorization: Optional[str] = Header(None),
) -> Dict[str, Any]:
    """Transcribe an audio file that's already stored in Supabase Storage."""
    try:
        user_id = auth_service.get_user_id_from_token(authorization)

        result = transcription_service.transcribe_recording(
            recording_id=recording_id,
            language_code=language_code,
            user_id=user_id,
        )

        return result

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Transcription failed: {str(e)}")


@router.get("/api/transcription/providers", include_in_schema=False)
async def list_providers() -> Dict[str, Any]:
    """List all available transcription providers."""
    return {
        "available": transcription_service.get_available_providers(),
        "all": transcription_service.get_provider_info(),
    }


@router.get("/api/transcription/providers/{provider}", include_in_schema=False)
async def get_provider(provider: str) -> Dict[str, Any]:
    """Get information about a specific provider."""
    try:
        return transcription_service.get_provider_info(provider)
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Provider not found: {str(e)}")


@router.post("/api/transcription/orchestrator", include_in_schema=False)
async def transcribe_with_orchestrator(
    file: UploadFile = File(...),
    config: str = Form(...),
) -> Dict[str, Any]:
    """
    Transcribe audio using a specified provider and configuration.
    The configuration should be a JSON string passed in the 'config' form field.
    """
    try:
        import json

        # Parse the configuration from the form field
        try:
            config_data = json.loads(config)
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid JSON in 'config' field.")

        # --- Temporary file creation ---
        temp_dir = "temp_recordings"
        os.makedirs(temp_dir, exist_ok=True)
        file_ext = os.path.splitext(file.filename or "")[1] or ".wav"
        temp_path = f"{temp_dir}/{uuid.uuid4()}{file_ext}"

        with open(temp_path, "wb") as f:
            content = await file.read()
            f.write(content)
        # -----------------------------------------

        try:
            # Extract parameters from the parsed config
            provider = config_data.get("provider")
            if not provider:
                raise ValueError("The 'provider' field is required in the config.")

            result = transcription_service.transcribe_with_provider(
                file_path=temp_path,
                provider=provider,
                language_code=config_data.get("language_code"),
                auto_detect=config_data.get("auto_detect", False),
                auto_fallback=config_data.get("auto_fallback", True),
                region=config_data.get("region"),
                credentials=config_data.get("credentials"),
            )

            return result

        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/api/transcription/orchestrator/recording/{recording_id}")
async def transcribe_recording_with_orchestrator(
    recording_id: str,
    provider: str = Body(...),
    credentials: Optional[Dict[str, Any]] = Body(None),
    language_code: Optional[str] = Query(None),
    auto_detect: Optional[bool] = Query(False),
    auto_fallback: bool = Query(True),
    region: Optional[str] = Query(None),
    authorization: Optional[str] = Header(None),
) -> Dict[str, Any]:
    """Transcribe a stored recording using specified provider."""
    try:
        user_id = auth_service.get_user_id_from_token(authorization)

        result = transcription_service.transcribe_recording(
            recording_id=recording_id,
            provider=provider,
            language_code=language_code,
            credentials=credentials,
            user_id=user_id,
        )

        return result

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
