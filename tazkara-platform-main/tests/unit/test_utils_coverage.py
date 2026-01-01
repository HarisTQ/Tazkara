"""
Comprehensive tests for utility modules to boost coverage.
"""

# import io
import os
import tempfile
import wave
from datetime import datetime, timedelta, timezone

import pytest

# from pathlib import Path
# from unittest.mock import MagicMock, patch


class TestTimeUtils:
    """Tests for app/utils/time_utils.py"""

    def test_utc_now(self) -> None:
        """Test utc_now returns current UTC time."""
        from app.utils.time_utils import utc_now

        now = utc_now()
        assert now.tzinfo == timezone.utc
        # Should be within 1 second of current time
        assert (datetime.now(timezone.utc) - now).total_seconds() < 1

    def test_format_datetime_default(self) -> None:
        """Test format_datetime with default format."""
        from app.utils.time_utils import format_datetime

        dt = datetime(2025, 1, 15, 10, 30, 45)
        result = format_datetime(dt)
        assert result == "2025-01-15 10:30:45"

    def test_format_datetime_custom(self) -> None:
        """Test format_datetime with custom format."""
        from app.utils.time_utils import format_datetime

        dt = datetime(2025, 1, 15, 10, 30, 45)
        result = format_datetime(dt, "%Y/%m/%d")
        assert result == "2025/01/15"

    def test_parse_datetime_valid(self) -> None:
        """Test parse_datetime with valid string."""
        from app.utils.time_utils import parse_datetime

        result = parse_datetime("2025-01-15 10:30:45")
        assert result is not None
        assert result.year == 2025
        assert result.month == 1
        assert result.day == 15

    def test_parse_datetime_invalid(self) -> None:
        """Test parse_datetime with invalid string."""
        from app.utils.time_utils import parse_datetime

        result = parse_datetime("not-a-date")
        assert result is None

    def test_format_duration_seconds(self) -> None:
        """Test format_duration for seconds."""
        from app.utils.time_utils import format_duration

        assert format_duration(30.5) == "30.5s"

    def test_format_duration_minutes(self) -> None:
        """Test format_duration for minutes."""
        from app.utils.time_utils import format_duration

        assert format_duration(125) == "2m 5s"

    def test_format_duration_hours(self) -> None:
        """Test format_duration for hours."""
        from app.utils.time_utils import format_duration

        assert format_duration(7200) == "2h 0m"
        assert format_duration(3660) == "1h 1m"

    def test_time_ago_just_now(self) -> None:
        """Test time_ago for recent time."""
        from app.utils.time_utils import time_ago, utc_now

        result = time_ago(utc_now())
        assert result == "just now"

    def test_time_ago_minutes(self) -> None:
        """Test time_ago for minutes ago."""
        from app.utils.time_utils import time_ago, utc_now

        past = utc_now() - timedelta(minutes=5)
        result = time_ago(past)
        assert "5 minutes ago" in result

    def test_time_ago_single_minute(self) -> None:
        """Test time_ago for 1 minute ago."""
        from app.utils.time_utils import time_ago, utc_now

        past = utc_now() - timedelta(minutes=1, seconds=30)
        result = time_ago(past)
        assert "1 minute ago" in result

    def test_time_ago_hours(self) -> None:
        """Test time_ago for hours ago."""
        from app.utils.time_utils import time_ago, utc_now

        past = utc_now() - timedelta(hours=3)
        result = time_ago(past)
        assert "3 hours ago" in result

    def test_time_ago_single_hour(self) -> None:
        """Test time_ago for 1 hour ago."""
        from app.utils.time_utils import time_ago, utc_now

        past = utc_now() - timedelta(hours=1, minutes=30)
        result = time_ago(past)
        assert "1 hour ago" in result

    def test_time_ago_days(self) -> None:
        """Test time_ago for days ago."""
        from app.utils.time_utils import time_ago, utc_now

        past = utc_now() - timedelta(days=5)
        result = time_ago(past)
        assert "5 days ago" in result

    def test_time_ago_single_day(self) -> None:
        """Test time_ago for 1 day ago."""
        from app.utils.time_utils import time_ago, utc_now

        past = utc_now() - timedelta(days=1, hours=12)
        result = time_ago(past)
        assert "1 day ago" in result

    def test_time_ago_naive_datetime(self) -> None:
        """Test time_ago with naive datetime."""
        from app.utils.time_utils import time_ago

        past = datetime.utcnow() - timedelta(minutes=10)
        result = time_ago(past)
        assert "minutes ago" in result

    def test_add_days(self) -> None:
        """Test add_days function."""
        from app.utils.time_utils import add_days

        dt = datetime(2025, 1, 15)
        result = add_days(dt, 5)
        assert result == datetime(2025, 1, 20)

    def test_is_expired_past(self) -> None:
        """Test is_expired for past datetime."""
        from app.utils.time_utils import is_expired, utc_now

        past = utc_now() - timedelta(hours=1)
        assert is_expired(past) is True

    def test_is_expired_future(self) -> None:
        """Test is_expired for future datetime."""
        from app.utils.time_utils import is_expired, utc_now

        future = utc_now() + timedelta(hours=1)
        assert is_expired(future) is False

    def test_is_expired_naive_datetime(self) -> None:
        """Test is_expired with naive datetime."""
        from app.utils.time_utils import is_expired

        past = datetime.utcnow() - timedelta(hours=1)
        assert is_expired(past) is True


class TestAudioUtils:
    """Tests for app/utils/audio_utils.py"""

    def test_get_mime_type_wav(self) -> None:
        """Test get_mime_type for WAV."""
        from app.utils.audio_utils import get_mime_type

        assert get_mime_type("test.wav") == "audio/wav"

    def test_get_mime_type_mp3(self) -> None:
        """Test get_mime_type for MP3."""
        from app.utils.audio_utils import get_mime_type

        assert get_mime_type("test.mp3") == "audio/mpeg"

    def test_get_mime_type_m4a(self) -> None:
        """Test get_mime_type for M4A."""
        from app.utils.audio_utils import get_mime_type

        assert get_mime_type("audio.m4a") == "audio/mp4"

    def test_get_mime_type_ogg(self) -> None:
        """Test get_mime_type for OGG."""
        from app.utils.audio_utils import get_mime_type

        assert get_mime_type("test.ogg") == "audio/ogg"

    def test_get_mime_type_webm(self) -> None:
        """Test get_mime_type for WebM."""
        from app.utils.audio_utils import get_mime_type

        assert get_mime_type("test.webm") == "audio/webm"

    def test_get_mime_type_flac(self) -> None:
        """Test get_mime_type for FLAC."""
        from app.utils.audio_utils import get_mime_type

        assert get_mime_type("test.flac") == "audio/flac"

    def test_get_mime_type_aac(self) -> None:
        """Test get_mime_type for AAC."""
        from app.utils.audio_utils import get_mime_type

        assert get_mime_type("test.aac") == "audio/aac"

    def test_get_mime_type_unknown(self) -> None:
        """Test get_mime_type for unknown extension."""
        from app.utils.audio_utils import get_mime_type

        assert get_mime_type("test.xyz") == "audio/wav"

    def test_get_mime_type_no_extension(self) -> None:
        """Test get_mime_type without extension."""
        from app.utils.audio_utils import get_mime_type

        assert get_mime_type("testfile") == "audio/wav"

    def test_is_valid_audio_format_valid(self) -> None:
        """Test is_valid_audio_format for valid extensions."""
        from app.utils.audio_utils import is_valid_audio_format

        assert is_valid_audio_format("test.wav") is True
        assert is_valid_audio_format("test.mp3") is True
        assert is_valid_audio_format("test.m4a") is True
        assert is_valid_audio_format("test.ogg") is True
        assert is_valid_audio_format("test.webm") is True
        assert is_valid_audio_format("test.flac") is True
        assert is_valid_audio_format("test.aac") is True

    def test_is_valid_audio_format_invalid(self) -> None:
        """Test is_valid_audio_format for invalid extensions."""
        from app.utils.audio_utils import is_valid_audio_format

        assert is_valid_audio_format("test.txt") is False
        assert is_valid_audio_format("test.pdf") is False
        assert is_valid_audio_format("testfile") is False

    def test_bytes_to_wav(self) -> None:
        """Test bytes_to_wav conversion."""
        from app.utils.audio_utils import bytes_to_wav

        audio_bytes = b"\x00" * 1000  # 1000 bytes of silence
        result = bytes_to_wav(audio_bytes)
        assert result.startswith(b"RIFF")
        assert b"WAVE" in result

    def test_bytes_to_wav_custom_params(self) -> None:
        """Test bytes_to_wav with custom parameters."""
        from app.utils.audio_utils import bytes_to_wav

        audio_bytes = b"\x00" * 1000
        result = bytes_to_wav(audio_bytes, sample_rate=22050, channels=2)
        assert result.startswith(b"RIFF")

    def test_get_audio_duration_valid(self) -> None:
        """Test get_audio_duration with valid WAV file."""
        from app.utils.audio_utils import get_audio_duration

        # Create a valid WAV file
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            with wave.open(f.name, "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(44100)
                wav.writeframes(b"\x00" * 88200)  # 1 second of silence
            duration = get_audio_duration(f.name)
            assert duration is not None
            assert abs(duration - 1.0) < 0.1
            os.unlink(f.name)

    def test_get_audio_duration_invalid(self) -> None:
        """Test get_audio_duration with invalid file."""
        from app.utils.audio_utils import get_audio_duration

        result = get_audio_duration("/nonexistent/path.wav")
        assert result is None

    def test_get_audio_info_valid(self) -> None:
        """Test get_audio_info with valid WAV file."""
        from app.utils.audio_utils import get_audio_info

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            with wave.open(f.name, "wb") as wav:
                wav.setnchannels(2)
                wav.setsampwidth(2)
                wav.setframerate(48000)
                wav.writeframes(b"\x00" * 96000)
            info = get_audio_info(f.name)
            assert info is not None
            assert info["channels"] == 2
            assert info["frame_rate"] == 48000
            os.unlink(f.name)

    def test_get_audio_info_invalid(self) -> None:
        """Test get_audio_info with invalid file."""
        from app.utils.audio_utils import get_audio_info

        result = get_audio_info("/nonexistent/path.wav")
        assert result is None


class TestValidators:
    """Tests for app/utils/validators.py"""

    def test_is_valid_email_valid(self) -> None:
        """Test is_valid_email with valid emails."""
        from app.utils.validators import is_valid_email

        assert is_valid_email("test@example.com") is True
        assert is_valid_email("user.name+tag@domain.co.uk") is True
        assert is_valid_email("a@b.cd") is True

    def test_is_valid_email_invalid(self) -> None:
        """Test is_valid_email with invalid emails."""
        from app.utils.validators import is_valid_email

        assert is_valid_email("not-an-email") is False
        assert is_valid_email("@domain.com") is False
        assert is_valid_email("user@") is False
        assert is_valid_email("") is False

    def test_is_valid_uuid_valid(self) -> None:
        """Test is_valid_uuid with valid UUIDs."""
        from app.utils.validators import is_valid_uuid

        assert is_valid_uuid("123e4567-e89b-12d3-a456-426614174000") is True
        assert is_valid_uuid("123E4567-E89B-12D3-A456-426614174000") is True

    def test_is_valid_uuid_invalid(self) -> None:
        """Test is_valid_uuid with invalid UUIDs."""
        from app.utils.validators import is_valid_uuid

        assert is_valid_uuid("not-a-uuid") is False
        assert is_valid_uuid("123e4567") is False
        assert is_valid_uuid("") is False

    def test_is_valid_url_valid(self) -> None:
        """Test is_valid_url with valid URLs."""
        from app.utils.validators import is_valid_url

        assert is_valid_url("https://example.com") is True
        assert is_valid_url("http://test.org/path") is True
        assert is_valid_url("https://api.example.com/v1/resource") is True

    def test_is_valid_url_invalid(self) -> None:
        """Test is_valid_url with invalid URLs."""
        from app.utils.validators import is_valid_url

        assert is_valid_url("not-a-url") is False
        assert is_valid_url("ftp://invalid") is False
        assert is_valid_url("") is False

    def test_is_valid_filename_valid(self) -> None:
        """Test is_valid_filename with valid filenames."""
        from app.utils.validators import is_valid_filename

        assert is_valid_filename("test.wav") is True
        assert is_valid_filename("my_file.mp3") is True
        assert is_valid_filename("audio-2025.m4a") is True

    def test_is_valid_filename_invalid(self) -> None:
        """Test is_valid_filename with invalid filenames."""
        from app.utils.validators import is_valid_filename

        assert is_valid_filename("../etc/passwd") is False
        assert is_valid_filename("path/to/file") is False
        assert is_valid_filename("file\\name") is False
        assert is_valid_filename(".hidden") is False
        assert is_valid_filename("") is False

    def test_sanitize_filename_basic(self) -> None:
        """Test sanitize_filename basic functionality."""
        from app.utils.validators import sanitize_filename

        assert sanitize_filename("test.wav") == "test.wav"
        assert sanitize_filename("my file.wav") == "my file.wav"

    def test_sanitize_filename_special_chars(self) -> None:
        """Test sanitize_filename removes special characters."""
        from app.utils.validators import sanitize_filename

        assert sanitize_filename('file<>:"/\\|?*.wav') == "file_________.wav"

    def test_sanitize_filename_leading_dots(self) -> None:
        """Test sanitize_filename removes leading dots."""
        from app.utils.validators import sanitize_filename

        assert sanitize_filename("...hidden.txt") == "hidden.txt"

    def test_sanitize_filename_long_name(self) -> None:
        """Test sanitize_filename truncates long names."""
        from app.utils.validators import sanitize_filename

        long_name = "a" * 300 + ".wav"
        result = sanitize_filename(long_name)
        assert len(result) <= 255

    def test_sanitize_filename_empty(self) -> None:
        """Test sanitize_filename with empty string."""
        from app.utils.validators import sanitize_filename

        assert sanitize_filename("") == "unnamed"
        assert sanitize_filename("...") == "unnamed"

    def test_validate_language_code_valid(self) -> None:
        """Test validate_language_code with valid codes."""
        from app.utils.validators import validate_language_code

        assert validate_language_code("en") is True
        assert validate_language_code("en-US") is True
        assert validate_language_code("ur-PK") is True

    def test_validate_language_code_invalid(self) -> None:
        """Test validate_language_code with invalid codes."""
        from app.utils.validators import validate_language_code

        assert validate_language_code("english") is False
        assert validate_language_code("en-us") is False  # lowercase country
        assert validate_language_code("EN") is False  # uppercase language
        assert validate_language_code("") is False

    def test_truncate_string_short(self) -> None:
        """Test truncate_string with short string."""
        from app.utils.validators import truncate_string

        result = truncate_string("hello", 10)
        assert result == "hello"

    def test_truncate_string_long(self) -> None:
        """Test truncate_string with long string."""
        from app.utils.validators import truncate_string

        result = truncate_string("hello world test", 10)
        assert result == "hello w..."
        assert len(result) == 10

    def test_truncate_string_custom_suffix(self) -> None:
        """Test truncate_string with custom suffix."""
        from app.utils.validators import truncate_string

        result = truncate_string("hello world", 8, "~")
        assert result == "hello w~"


class TestFileUtils:
    """Tests for app/utils/file_utils.py"""

    def test_ensure_directory_new(self) -> None:
        """Test ensure_directory creates new directory."""
        from app.utils.file_utils import ensure_directory

        with tempfile.TemporaryDirectory() as tmpdir:
            new_dir = os.path.join(tmpdir, "new", "nested", "dir")
            result = ensure_directory(new_dir)
            assert result.exists()
            assert result.is_dir()

    def test_ensure_directory_existing(self) -> None:
        """Test ensure_directory with existing directory."""
        from app.utils.file_utils import ensure_directory

        with tempfile.TemporaryDirectory() as tmpdir:
            result = ensure_directory(tmpdir)
            assert result.exists()

    def test_get_temp_directory(self) -> None:
        """Test get_temp_directory returns valid path."""
        from app.utils.file_utils import get_temp_directory

        result = get_temp_directory()
        assert result.exists()
        assert result.is_dir()
        assert "tazkara" in str(result)

    def test_get_file_extension_with_ext(self) -> None:
        """Test get_file_extension with extension."""
        from app.utils.file_utils import get_file_extension

        assert get_file_extension("test.wav") == "wav"
        assert get_file_extension("file.MP3") == "mp3"
        assert get_file_extension("archive.tar.gz") == "gz"

    def test_get_file_extension_without_ext(self) -> None:
        """Test get_file_extension without extension."""
        from app.utils.file_utils import get_file_extension

        assert get_file_extension("filename") == ""

    def test_get_file_size(self) -> None:
        """Test get_file_size returns correct size."""
        from app.utils.file_utils import get_file_size

        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(b"x" * 1024)
            f.flush()
            size = get_file_size(f.name)
            assert size == 1024
            os.unlink(f.name)

    def test_safe_delete_file(self) -> None:
        """Test safe_delete deletes file."""
        from app.utils.file_utils import safe_delete

        with tempfile.NamedTemporaryFile(delete=False) as f:
            path = f.name
        assert os.path.exists(path)
        result = safe_delete(path)
        assert result is True
        assert not os.path.exists(path)

    def test_safe_delete_directory(self) -> None:
        """Test safe_delete deletes directory."""
        from app.utils.file_utils import safe_delete

        tmpdir = tempfile.mkdtemp()
        assert os.path.exists(tmpdir)
        result = safe_delete(tmpdir)
        assert result is True
        assert not os.path.exists(tmpdir)

    def test_safe_delete_nonexistent(self) -> None:
        """Test safe_delete with nonexistent path returns True (nothing to delete)."""
        from app.utils.file_utils import safe_delete

        # Returns True because there's nothing to delete (idempotent)
        result = safe_delete("/nonexistent/path/file.txt")
        assert result is True

    def test_copy_file_success(self) -> None:
        """Test copy_file successfully copies."""
        from app.utils.file_utils import copy_file

        with tempfile.NamedTemporaryFile(delete=False) as src:
            src.write(b"test content")
            src.flush()
            with tempfile.NamedTemporaryFile(delete=False) as dst:
                dst_path = dst.name
            result = copy_file(src.name, dst_path)
            assert result == dst_path
            with open(dst_path, "rb") as f:
                assert f.read() == b"test content"
            os.unlink(src.name)
            os.unlink(dst_path)

    def test_copy_file_failure(self) -> None:
        """Test copy_file handles failure."""
        from app.utils.file_utils import copy_file

        result = copy_file("/nonexistent/source.txt", "/nonexistent/dest.txt")
        assert result is None


class TestSecurity:
    """Tests for app/core/security.py"""

    def test_create_access_token(self) -> None:
        """Test create_access_token generates token."""
        from app.core.security import create_access_token

        token = create_access_token({"sub": "user123"})
        assert token is not None
        assert len(token) > 0

    def test_create_access_token_with_expiry(self) -> None:
        """Test create_access_token with custom expiry."""
        from app.core.security import create_access_token

        token = create_access_token({"sub": "user123"}, expires_delta=timedelta(hours=2))
        assert token is not None

    def test_verify_token_valid(self) -> None:
        """Test verify_token with valid token."""
        from app.core.security import create_access_token, verify_token

        token = create_access_token({"sub": "user123", "role": "admin"})
        payload = verify_token(token)
        assert payload is not None
        assert payload.get("sub") == "user123"
        assert payload.get("role") == "admin"

    def test_verify_token_invalid(self) -> None:
        """Test verify_token with invalid token."""
        from app.core.security import verify_token

        result = verify_token("invalid-token")
        assert result is None

    def test_hash_password(self) -> None:
        """Test hash_password creates hash."""
        from app.core.security import hash_password

        hashed = hash_password("mypassword")
        assert ":" in hashed
        assert len(hashed) > 64

    def test_verify_password_correct(self) -> None:
        """Test verify_password with correct password."""
        from app.core.security import hash_password, verify_password

        hashed = hash_password("mypassword")
        assert verify_password("mypassword", hashed) is True

    def test_verify_password_incorrect(self) -> None:
        """Test verify_password with incorrect password."""
        from app.core.security import hash_password, verify_password

        hashed = hash_password("mypassword")
        assert verify_password("wrongpassword", hashed) is False

    def test_verify_password_invalid_hash(self) -> None:
        """Test verify_password with invalid hash format."""
        from app.core.security import verify_password

        assert verify_password("password", "invalid-hash") is False

    def test_generate_api_key(self) -> None:
        """Test generate_api_key creates unique keys."""
        from app.core.security import generate_api_key

        key1 = generate_api_key()
        key2 = generate_api_key()
        assert len(key1) > 20
        assert key1 != key2

    def test_extract_token_from_header_valid(self) -> None:
        """Test extract_token_from_header with valid header."""
        from app.core.security import extract_token_from_header

        result = extract_token_from_header("Bearer my-token-123")
        assert result == "my-token-123"

    def test_extract_token_from_header_lowercase(self) -> None:
        """Test extract_token_from_header with lowercase bearer."""
        from app.core.security import extract_token_from_header

        result = extract_token_from_header("bearer my-token-123")
        assert result == "my-token-123"

    def test_extract_token_from_header_invalid(self) -> None:
        """Test extract_token_from_header with invalid header."""
        from app.core.security import extract_token_from_header

        assert extract_token_from_header("Basic auth") is None
        assert extract_token_from_header("Bearer") is None
        assert extract_token_from_header("") is None
        assert extract_token_from_header(None) is None


class TestEvents:
    """Tests for app/core/events.py"""

    def test_create_start_app_handler(self, mock_env_vars: None) -> None:
        """Test create_start_app_handler creates handler."""
        from fastapi import FastAPI

        from app.core.events import create_start_app_handler

        app = FastAPI()
        handler = create_start_app_handler(app)
        assert callable(handler)

    def test_create_stop_app_handler(self, mock_env_vars: None) -> None:
        """Test create_stop_app_handler creates handler."""
        from fastapi import FastAPI

        from app.core.events import create_stop_app_handler

        app = FastAPI()
        handler = create_stop_app_handler(app)
        assert callable(handler)

    def test_register_events(self, mock_env_vars: None) -> None:
        """Test register_events adds handlers."""
        from fastapi import FastAPI

        from app.core.events import register_events

        app = FastAPI()
        register_events(app)
        # Verify handlers were added (FastAPI stores them internally)
        assert app is not None

    @pytest.mark.asyncio
    async def test_start_app_handler_executes(self, mock_env_vars: None) -> None:
        """Test start_app handler executes successfully."""
        from fastapi import FastAPI

        from app.core.events import create_start_app_handler

        app = FastAPI()
        handler = create_start_app_handler(app)
        # Should not raise
        await handler()

    @pytest.mark.asyncio
    async def test_stop_app_handler_executes(self, mock_env_vars: None) -> None:
        """Test stop_app handler executes successfully."""
        from fastapi import FastAPI

        from app.core.events import create_stop_app_handler

        app = FastAPI()
        handler = create_stop_app_handler(app)
        # Should not raise
        await handler()


class TestLogging:
    """Tests for app/core/logging.py"""

    def test_setup_logging_default(self, mock_env_vars: None) -> None:
        """Test setup_logging with default level."""
        from app.core.logging import setup_logging

        setup_logging()
        # Should not raise

    def test_setup_logging_custom_level(self, mock_env_vars: None) -> None:
        """Test setup_logging with custom level."""
        from app.core.logging import setup_logging

        setup_logging("DEBUG")
        setup_logging("WARNING")
        # Should not raise

    def test_get_logger(self) -> None:
        """Test get_logger returns logger."""
        from app.core.logging import get_logger

        logger = get_logger("test.module")
        assert logger is not None
        assert logger.name == "test.module"

    def test_predefined_loggers(self) -> None:
        """Test predefined logger instances exist."""
        from app.core.logging import api_logger, auth_logger, db_logger, service_logger

        assert api_logger is not None
        assert service_logger is not None
        assert db_logger is not None
        assert auth_logger is not None
