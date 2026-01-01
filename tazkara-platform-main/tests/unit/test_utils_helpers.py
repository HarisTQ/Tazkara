"""
Tests for src/utils/helpers.py - Utility Functions.
"""

import uuid

from app.utils.helpers import generate_uuid, get_file_extension, mask_api_key, safe_get


class TestGetFileExtension:
    """Test the get_file_extension function."""

    def test_get_extension_with_dot(self) -> None:
        """Test getting extension from filename with dot."""
        assert get_file_extension("test.wav") == "wav"
        assert get_file_extension("test.mp3") == "mp3"
        assert get_file_extension("file.txt") == "txt"

    def test_get_extension_multiple_dots(self) -> None:
        """Test getting extension from filename with multiple dots."""
        assert get_file_extension("test.file.wav") == "wav"
        assert get_file_extension("my.audio.file.mp3") == "mp3"

    def test_get_extension_no_dot(self) -> None:
        """Test default extension when no dot in filename."""
        assert get_file_extension("testfile") == "wav"
        assert get_file_extension("audio") == "wav"

    def test_get_extension_custom_default(self) -> None:
        """Test custom default extension."""
        assert get_file_extension("testfile", default="mp3") == "mp3"
        assert get_file_extension("audio", default="ogg") == "ogg"

    def test_get_extension_empty_after_dot(self) -> None:
        """Test extension when dot is at end."""
        # This returns empty string after the dot
        assert get_file_extension("test.") == ""


class TestGenerateUuid:
    """Test the generate_uuid function."""

    def test_generate_uuid_returns_string(self) -> None:
        """Test that generate_uuid returns a string."""
        result = generate_uuid()
        assert isinstance(result, str)

    def test_generate_uuid_valid_format(self) -> None:
        """Test that generate_uuid returns a valid UUID."""
        result = generate_uuid()
        # Should be parseable as UUID
        parsed = uuid.UUID(result)
        assert str(parsed) == result

    def test_generate_uuid_uniqueness(self) -> None:
        """Test that generate_uuid generates unique values."""
        uuids = [generate_uuid() for _ in range(100)]
        assert len(uuids) == len(set(uuids))  # All unique


class TestMaskApiKey:
    """Test the mask_api_key function."""

    def test_mask_normal_key(self) -> None:
        """Test masking a normal API key."""
        key = "sk-1234567890abcdefghijklmnop"
        result = mask_api_key(key)
        assert result.startswith("sk-12345")
        assert result.endswith("...mnop")

    def test_mask_empty_key(self) -> None:
        """Test masking an empty key."""
        assert mask_api_key("") == "***"
        assert mask_api_key(None) == "***"  # type: ignore

    def test_mask_short_key(self) -> None:
        """Test masking a key shorter than threshold."""
        assert mask_api_key("short") == "***"
        assert mask_api_key("abc") == "***"

    def test_mask_custom_show_chars(self) -> None:
        """Test masking with custom show_chars."""
        key = "sk-1234567890abcdefghijklmnop"
        result = mask_api_key(key, show_chars=4)
        assert result.startswith("sk-1")
        assert "..." in result

    def test_mask_exact_threshold(self) -> None:
        """Test masking at exact threshold length."""
        # With default show_chars=8, key length <= 16 returns ***
        key = "1234567890123456"  # 16 chars
        assert mask_api_key(key) == "***"

        key = "12345678901234567"  # 17 chars
        result = mask_api_key(key)
        assert result != "***"


class TestSafeGet:
    """Test the safe_get function."""

    def test_safe_get_existing_key(self) -> None:
        """Test getting an existing key."""
        data = {"name": "test", "value": "123"}
        assert safe_get(data, "name") == "test"
        assert safe_get(data, "value") == "123"

    def test_safe_get_missing_key(self) -> None:
        """Test getting a missing key."""
        data = {"name": "test"}
        assert safe_get(data, "missing") is None

    def test_safe_get_with_default(self) -> None:
        """Test getting with a custom default."""
        data = {"name": "test"}
        assert safe_get(data, "missing", "default") == "default"
        assert safe_get(data, "missing", "") == ""

    def test_safe_get_none_data(self) -> None:
        """Test with None data."""
        assert safe_get(None, "key") is None  # type: ignore
        assert safe_get(None, "key", "default") == "default"  # type: ignore

    def test_safe_get_empty_dict(self) -> None:
        """Test with empty dictionary."""
        assert safe_get({}, "key") is None
        assert safe_get({}, "key", "default") == "default"
