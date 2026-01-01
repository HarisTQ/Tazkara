"""
Health and status schemas.
"""

from typing import Dict

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    version: str
    python_version: str
    timestamp: str
    dependencies: Dict[str, str]


class VersionResponse(BaseModel):
    """Version response."""

    version: str
    status: str
