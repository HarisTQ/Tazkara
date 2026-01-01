"""
Custom validators for input validation.
"""

import re


def is_valid_email(email: str) -> bool:
    """Validate email format."""
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    return bool(re.match(pattern, email))


def is_valid_uuid(uuid_string: str) -> bool:
    """Validate UUID format."""
    pattern = r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
    return bool(re.match(pattern, uuid_string.lower()))


def is_valid_url(url: str) -> bool:
    """Validate URL format."""
    pattern = r"^https?://[^\s/$.?#].[^\s]*$"
    return bool(re.match(pattern, url))


def is_valid_filename(filename: str) -> bool:
    """Validate filename (no path traversal, etc.)."""
    if not filename:
        return False
    # Reject path traversal attempts
    if ".." in filename or "/" in filename or "\\" in filename:
        return False
    # Reject hidden files
    if filename.startswith("."):
        return False
    return True


def sanitize_filename(filename: str) -> str:
    """Sanitize filename by removing unsafe characters."""
    # Remove path separators and special chars
    safe = re.sub(r'[<>:"/\\|?*]', "_", filename)
    # Remove leading dots
    safe = safe.lstrip(".")
    # Limit length
    if len(safe) > 255:
        name, ext = safe.rsplit(".", 1) if "." in safe else (safe, "")
        safe = name[: 255 - len(ext) - 1] + "." + ext if ext else name[:255]
    return safe or "unnamed"


def validate_language_code(code: str) -> bool:
    """Validate language code format (e.g., en-US, ur-PK)."""
    pattern = r"^[a-z]{2}(-[A-Z]{2})?$"
    return bool(re.match(pattern, code))


def truncate_string(s: str, max_length: int, suffix: str = "...") -> str:
    """Truncate string to max length with suffix."""
    if len(s) <= max_length:
        return s
    return s[: max_length - len(suffix)] + suffix
