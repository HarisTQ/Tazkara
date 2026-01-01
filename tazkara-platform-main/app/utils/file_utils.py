"""
File operation utilities.
"""

import os
import shutil
import tempfile
from pathlib import Path
from typing import Optional


def ensure_directory(path: str) -> Path:
    """Ensure directory exists, create if not."""
    dir_path = Path(path)
    dir_path.mkdir(parents=True, exist_ok=True)
    return dir_path


def get_temp_directory() -> Path:
    """Get temporary directory for file operations."""
    temp_dir = Path(tempfile.gettempdir()) / "tazkara"
    temp_dir.mkdir(parents=True, exist_ok=True)
    return temp_dir


def get_file_extension(filename: str) -> str:
    """Extract file extension from filename."""
    if "." in filename:
        return filename.rsplit(".", 1)[-1].lower()
    return ""


def get_file_size(path: str) -> int:
    """Get file size in bytes."""
    return os.path.getsize(path)


def safe_delete(path: str) -> bool:
    """Safely delete a file or directory."""
    try:
        if os.path.isfile(path):
            os.remove(path)
        elif os.path.isdir(path):
            shutil.rmtree(path)
        return True
    except Exception:
        return False


def copy_file(src: str, dst: str) -> Optional[str]:
    """Copy file from source to destination."""
    try:
        shutil.copy2(src, dst)
        return dst
    except Exception:
        return None
