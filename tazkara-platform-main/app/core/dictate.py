"""
Dictate Feature - Seamless voice recording, upload, and transcription
Handles the complete flow: record → upload → transcribe with low latency
"""

import logging
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, AsyncGenerator, Dict, Optional

from .mic import record_voice, record_voice_auto_stop
from .transcribe import transcribe

# Configure logging
logger = logging.getLogger(__name__)


def dictate_from_mic(
    duration_seconds: float,
    supabase_client: Any,
    storage_bucket: str = "recordings",
    save_to_storage: bool = True,
) -> Dict[str, Any]:
    """
    Complete dictation flow from microphone:
    1. Record audio from mic
    2. Transcribe the audio
    3. Optionally upload to Supabase
    4. Return transcript and metadata

    Args:
        duration_seconds: How long to record
        supabase_client: Supabase client instance
        storage_bucket: Supabase storage bucket name
        save_to_storage: Whether to save to Supabase storage

    Returns:
        Dict with transcript, file_url, recording_id, etc.
    """
    # Step 1: Record from microphone
    temp_dir = Path("temp_recordings")
    recording_path = record_voice(duration_seconds=duration_seconds, output_dir=temp_dir)

    try:
        # Step 2: Auto-detect language during full transcription
        # This uses the entire audio (not just 5 seconds) for better accuracy
        transcription_result = transcribe(str(recording_path), auto_detect=True, region=None)

        # If confidence is below 50%, retry with Urdu as fallback
        confidence = float(transcription_result.get("confidence", 0))
        if confidence < 0.5:
            logger.info(
                f"Low confidence ({transcription_result.get('confidence')}), "
                "retrying with Urdu (ur-PK) as fallback"
            )
            transcription_result = transcribe(
                str(recording_path), language_code="ur-PK", alternative_languages=["en-US", "hi-IN"]
            )

        result = {
            "transcript": transcription_result["transcript"],
            "detected_language": transcription_result["detected_language"],
            "language_name": transcription_result["language_name"],
            "confidence": transcription_result["confidence"],
            "duration_seconds": duration_seconds,
            "timestamp": datetime.now().isoformat(),
        }

        # Step 3: Upload to Supabase (optional) with detected language
        if save_to_storage:
            detected_lang_str = transcription_result.get("detected_language")
            detected_lang_str = str(detected_lang_str) if detected_lang_str else None
            upload_result = _upload_to_storage(
                recording_path,
                supabase_client,
                storage_bucket,
                detected_language=detected_lang_str,
            )
            result.update(upload_result)

        return result

    finally:
        # Cleanup: Remove temporary recording file
        try:
            if recording_path.exists():
                recording_path.unlink()
            # Remove temp directory if empty
            if temp_dir.exists() and not any(temp_dir.iterdir()):
                temp_dir.rmdir()
        except Exception as e:
            logger.warning(f"Failed to cleanup temp file {recording_path}: {e}")


def dictate_from_file(
    file_path: str,
    supabase_client: Any,
    storage_bucket: str = "recordings",
    save_to_storage: bool = True,
    original_filename: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Complete dictation flow from uploaded file:
    1. Transcribe the audio file
    2. Optionally upload to Supabase
    3. Return transcript and metadata

    Args:
        file_path: Path to the audio file
        supabase_client: Supabase client instance
        storage_bucket: Supabase storage bucket name
        save_to_storage: Whether to save to Supabase storage
        original_filename: Original filename (for storage metadata)

    Returns:
        Dict with transcript, file_url, recording_id, etc.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Audio file not found: {file_path}")

    # Step 1: Auto-detect language during full transcription
    # This uses the entire audio (not just 5 seconds) for better accuracy
    transcription_result = transcribe(file_path, auto_detect=True, region=None)

    # If confidence is below 50%, retry with Urdu as fallback
    confidence = float(transcription_result.get("confidence", 0))
    if confidence < 0.5:
        logger.info(
            f"Low confidence ({transcription_result.get('confidence')}), "
            "retrying with Urdu (ur-PK) as fallback"
        )
        transcription_result = transcribe(
            file_path, language_code="ur-PK", alternative_languages=["en-US", "hi-IN"]
        )

    result = {
        "transcript": transcription_result["transcript"],
        "detected_language": transcription_result["detected_language"],
        "language_name": transcription_result["language_name"],
        "confidence": transcription_result["confidence"],
        "timestamp": datetime.now().isoformat(),
    }

    # Step 2: Upload to Supabase (optional) with detected language
    if save_to_storage:
        detected_lang_str = transcription_result.get("detected_language")
        detected_lang_str = str(detected_lang_str) if detected_lang_str else None
        upload_result = _upload_to_storage(
            Path(file_path),
            supabase_client,
            storage_bucket,
            original_filename,
            detected_language=detected_lang_str,
        )
        result.update(upload_result)

    return result


def dictate_from_bytes(
    audio_data: bytes,
    filename: str,
    supabase_client: Any,
    storage_bucket: str = "recordings",
    save_to_storage: bool = True,
) -> Dict[str, Any]:
    """
    Complete dictation flow from audio bytes:
    1. Save bytes to temporary file
    2. Transcribe the audio
    3. Optionally upload to Supabase
    4. Return transcript and metadata

    Args:
        audio_data: Audio file bytes
        filename: Original filename
        supabase_client: Supabase client instance
        storage_bucket: Supabase storage bucket name
        save_to_storage: Whether to save to Supabase storage

    Returns:
        Dict with transcript, file_url, recording_id, etc.
    """
    # Create temporary file
    temp_dir = Path("temp_recordings")
    temp_dir.mkdir(parents=True, exist_ok=True)

    temp_path = temp_dir / f"temp_{uuid.uuid4()}.wav"

    try:
        # Write bytes to temp file
        with open(temp_path, "wb") as f:
            f.write(audio_data)

        # Use dictate_from_file for the rest
        return dictate_from_file(
            str(temp_path), supabase_client, storage_bucket, save_to_storage, filename
        )

    finally:
        # Cleanup
        try:
            if temp_path.exists():
                temp_path.unlink()
            if temp_dir.exists() and not any(temp_dir.iterdir()):
                temp_dir.rmdir()
        except Exception as e:
            logger.warning(f"Failed to cleanup temp file {temp_path}: {e}")


def _upload_to_storage(
    file_path: Path,
    supabase_client: Any,
    storage_bucket: str,
    original_filename: Optional[str] = None,
    detected_language: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Upload audio file to Supabase storage and save metadata to database.

    Args:
        file_path: Path to the audio file
        supabase_client: Supabase client instance
        storage_bucket: Storage bucket name
        original_filename: Original filename for metadata
        detected_language: Auto-detected language code (e.g., en-US, ur-PK)

    Returns:
        Dict with file_url, recording_id, storage_path
    """
    # Read file data
    with open(file_path, "rb") as f:
        data = f.read()

    # Generate unique storage path
    file_id = str(uuid.uuid4())
    file_extension = file_path.suffix
    storage_path = f"{file_id}{file_extension}"

    # Get filename for metadata
    filename = original_filename or file_path.name

    # Upload to Supabase Storage
    supabase_client.storage.from_(storage_bucket).upload(
        path=storage_path, file=data, file_options={"content-type": "audio/wav", "upsert": "false"}
    )

    # Get public URL
    try:
        file_url = supabase_client.storage.from_(storage_bucket).get_public_url(storage_path)
        if isinstance(file_url, dict):
            file_url = file_url.get("publicUrl") or file_url.get("signedUrl")
    except Exception:
        # Construct URL manually if API call fails
        supabase_url = os.getenv("SUPABASE_URL", "").rstrip("/")
        file_url = f"{supabase_url}/storage/v1/object/public/{storage_bucket}/{storage_path}"

    # Store metadata in database including detected language
    db_record = {
        "filename": filename,
        "storage_path": storage_path,
        "file_url": file_url,
        "file_size": len(data),
        "content_type": "audio/wav",
    }

    # Add detected_language if available
    if detected_language:
        db_record["detected_language"] = detected_language

    db_response = supabase_client.table("recordings").insert(db_record).execute()

    # Extract recording ID
    recording_id = None
    if hasattr(db_response, "data") and db_response.data:
        recording_id = db_response.data[0].get("id")

    return {
        "file_url": file_url,
        "recording_id": recording_id,
        "storage_path": storage_path,
        "file_size": len(data),
    }


async def stream_dictate_from_mic(  # pragma: no cover
    duration_seconds: float, chunk_duration: float = 2.0
) -> AsyncGenerator[Dict[str, Any], None]:
    """
    Stream transcription results in real-time as recording progresses.

    This provides a low-latency streaming experience by:
    1. Recording audio in chunks
    2. Transcribing each chunk immediately
    3. Yielding results as they become available

    Args:
        duration_seconds: Total recording duration
        chunk_duration: Duration of each chunk to process

    Yields:
        Dict with partial transcript, chunk_number, is_final, etc.
    """
    import numpy as np
    import sounddevice as sd
    from google.cloud.speech_v1 import (
        RecognitionConfig,
        SpeechClient,
        StreamingRecognitionConfig,
        StreamingRecognizeRequest,
    )

    sample_rate = 16000  # Required for streaming recognition
    client = SpeechClient.from_service_account_file(
        os.path.join(os.getcwd(), "windy-nova-471104-p8-d094fdffa8e8.json")
    )

    config = RecognitionConfig(
        encoding=RecognitionConfig.AudioEncoding.LINEAR16,
        sample_rate_hertz=sample_rate,
        language_code="ur-PK",
        alternative_language_codes=["en-US"],
    )

    streaming_config = StreamingRecognitionConfig(config=config, interim_results=True)

    def audio_generator():
        """Generate audio chunks from microphone."""
        chunk_frames = int(chunk_duration * sample_rate)
        total_chunks = int(duration_seconds / chunk_duration)

        for chunk_num in range(total_chunks):
            # Record chunk
            audio_chunk = sd.rec(chunk_frames, samplerate=sample_rate, channels=1, dtype=np.int16)
            sd.wait()

            # Convert to bytes
            audio_bytes = audio_chunk.tobytes()
            yield audio_bytes, chunk_num, chunk_num == total_chunks - 1

    # Stream recognition
    chunk_num = 0
    full_transcript = ""

    try:
        for audio_bytes, chunk_num, is_final_chunk in audio_generator():
            # Create streaming request
            request = StreamingRecognizeRequest(audio_content=audio_bytes)
            requests = [StreamingRecognizeRequest(streaming_config=streaming_config), request]

            # Get streaming response
            responses = client.streaming_recognize(requests=iter(requests))

            for response in responses:
                for result in response.results:
                    transcript = result.alternatives[0].transcript
                    is_final = result.is_final

                    if is_final:
                        full_transcript += transcript + " "

                    yield {
                        "chunk_number": chunk_num,
                        "partial_transcript": transcript,
                        "full_transcript": full_transcript.strip(),
                        "is_final": is_final,
                        "is_final_chunk": is_final_chunk,
                        "confidence": result.alternatives[0].confidence if is_final else None,
                        "timestamp": datetime.now().isoformat(),
                    }

    except Exception as e:
        yield {"error": str(e), "chunk_number": chunk_num, "timestamp": datetime.now().isoformat()}


def dictate_auto_stop(
    supabase_client: Any,
    storage_bucket: str = "recordings",
    save_to_storage: bool = True,
    max_duration: float = 60.0,
    silence_duration: float = 1.5,
    sensitivity: int = 3,
) -> Dict[str, Any]:
    """
    Auto-stop dictation: Automatically detects when user finishes
    speaking.

    This function provides a ChatGPT-like voice experience:
    1. User starts speaking
    2. System detects speech automatically
    3. Records until user stops speaking (1.5s silence)
    4. Transcribes with language detection
    5. Optionally saves to Supabase

    Args:
        supabase_client: Supabase client instance
        storage_bucket: Supabase storage bucket name
        save_to_storage: Whether to save to Supabase storage
        max_duration: Maximum recording duration (safety limit)
        silence_duration: Seconds of silence before auto-stopping
        sensitivity: VAD sensitivity (1-3, where 3 is most aggressive)

    Returns:
        Dict with transcript, detected_language, confidence, etc.

    Example:
        # User speaks naturally, system auto-detects end
        result = dictate_auto_stop(supabase_client)
        print(result['transcript'])  # Transcribed text
        print(result['detected_language'])  # e.g., "ko-KR"
    """
    # Step 1: Record with auto-stop detection
    temp_dir = Path("temp_recordings")
    recording_path = record_voice_auto_stop(
        max_duration_seconds=max_duration,
        silence_duration=silence_duration,
        output_dir=temp_dir,
        sensitivity=sensitivity,
    )

    try:
        # Step 2: Auto-detect language during full transcription
        # This uses the entire audio (not just 5 seconds) for better accuracy
        transcription_result = transcribe(str(recording_path), auto_detect=True, region=None)

        result = {
            "transcript": transcription_result["transcript"],
            "detected_language": transcription_result["detected_language"],
            "language_name": transcription_result["language_name"],
            "confidence": transcription_result["confidence"],
            "timestamp": datetime.now().isoformat(),
            "auto_stopped": True,
        }

        # Step 3: Upload to Supabase (optional) with detected language
        if save_to_storage:
            detected_lang_str = transcription_result.get("detected_language")
            detected_lang_str = str(detected_lang_str) if detected_lang_str else None
            upload_result = _upload_to_storage(
                recording_path,
                supabase_client,
                storage_bucket,
                detected_language=detected_lang_str,
            )
            result.update(upload_result)

        return result

    finally:
        # Cleanup temporary file
        if recording_path.exists():
            recording_path.unlink()
