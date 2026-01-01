"""
Audio processing utilities.
"""

import io
import wave
from typing import Optional


def get_audio_duration(file_path: str) -> Optional[float]:
    """Get duration of audio file in seconds."""
    try:
        with wave.open(file_path, "rb") as wav_file:
            frames = wav_file.getnframes()
            rate = wav_file.getframerate()
            return frames / float(rate)
    except Exception:
        return None


def get_audio_info(file_path: str) -> Optional[dict]:
    """Get audio file information."""
    try:
        with wave.open(file_path, "rb") as wav_file:
            return {
                "channels": wav_file.getnchannels(),
                "sample_width": wav_file.getsampwidth(),
                "frame_rate": wav_file.getframerate(),
                "n_frames": wav_file.getnframes(),
                "duration": wav_file.getnframes() / float(wav_file.getframerate()),
            }
    except Exception:
        return None


def get_mime_type(filename: str) -> str:
    """Get MIME type for audio file based on extension."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    mime_types = {
        "wav": "audio/wav",
        "mp3": "audio/mpeg",
        "m4a": "audio/mp4",
        "ogg": "audio/ogg",
        "webm": "audio/webm",
        "flac": "audio/flac",
        "aac": "audio/aac",
    }
    return mime_types.get(ext, "audio/wav")


def is_valid_audio_format(filename: str) -> bool:
    """Check if file has valid audio extension."""
    valid_extensions = {"wav", "mp3", "m4a", "ogg", "webm", "flac", "aac"}
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return ext in valid_extensions


def bytes_to_wav(audio_bytes: bytes, sample_rate: int = 44100, channels: int = 1) -> bytes:
    """Convert raw audio bytes to WAV format."""
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav_file:
        wav_file.setnchannels(channels)
        wav_file.setsampwidth(2)  # 16-bit
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(audio_bytes)
    return buffer.getvalue()
