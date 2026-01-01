"""
Authentication-related exceptions.
"""

from typing import Optional

from app.exceptions.base import AppException


class AuthenticationError(AppException):
    """Authentication failed exception."""

    def __init__(self, message: str = "Authentication failed"):
        super().__init__(message, code="AUTH_FAILED")


class InvalidTokenError(AppException):
    """Invalid or expired token exception."""

    def __init__(self, message: str = "Invalid or expired token"):
        super().__init__(message, code="INVALID_TOKEN")


class InsufficientPermissionsError(AppException):
    """Insufficient permissions exception."""

    def __init__(self, resource: Optional[str] = None):
        message = "Insufficient permissions"
        if resource:
            message = f"Insufficient permissions to access {resource}"
        super().__init__(message, code="FORBIDDEN")


class TokenExpiredError(AppException):
    """Token expired exception."""

    def __init__(self):
        super().__init__("Token has expired", code="TOKEN_EXPIRED")
