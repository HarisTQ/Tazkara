"""
Storage-related exceptions.
"""

from typing import Optional

from app.exceptions.base import AppException


class StorageError(AppException):
    """Storage operation error exception."""

    def __init__(self, message: str, operation: Optional[str] = None):
        details = {}
        if operation:
            details["operation"] = operation
        super().__init__(message, code="STORAGE_ERROR", details=details)


class FileNotFoundError(AppException):
    """File not found in storage exception."""

    def __init__(self, path: str):
        super().__init__(
            message=f"File not found: {path}",
            code="FILE_NOT_FOUND",
            details={"path": path},
        )


class UploadError(AppException):
    """File upload error exception."""

    def __init__(self, message: str, filename: Optional[str] = None):
        details = {}
        if filename:
            details["filename"] = filename
        super().__init__(message, code="UPLOAD_ERROR", details=details)


class BucketError(AppException):
    """Storage bucket error exception."""

    def __init__(self, message: str, bucket: Optional[str] = None):
        details = {}
        if bucket:
            details["bucket"] = bucket
        super().__init__(message, code="BUCKET_ERROR", details=details)
