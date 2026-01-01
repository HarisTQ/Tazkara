"""
Storage service for Supabase bucket operations.
"""

import logging
import uuid
from typing import Any, Optional

from fastapi import HTTPException

from app.core.config import get_supabase_client, settings

logger = logging.getLogger(__name__)


class StorageService:
    """Service for managing Supabase storage operations."""

    def __init__(self):
        self.bucket_name = settings.STORAGE_BUCKET

    def _check_bucket_in_list(
        self, bucket: Any, bucket_name: str, bucket_name_lower: str = ""
    ) -> bool:
        """Check if a bucket matches the given name (case-insensitive)."""
        if not bucket_name_lower:
            bucket_name_lower = bucket_name.lower()

        if hasattr(bucket, "name"):
            name = str(bucket.name).lower() if bucket.name else ""
            bid = str(bucket.id).lower() if hasattr(bucket, "id") and bucket.id else ""
            return name == bucket_name_lower or bid == bucket_name_lower
        elif isinstance(bucket, dict):
            name = str(bucket.get("name", "")).lower()
            bid = str(bucket.get("id", "")).lower()
            return name == bucket_name_lower or bid == bucket_name_lower
        elif isinstance(bucket, str):
            return bucket.lower() == bucket_name_lower
        return False

    def _find_bucket_in_response(self, buckets: Any, bucket_name: str) -> bool:
        """Find bucket in various response formats."""
        bucket_name_lower = bucket_name.lower()

        if isinstance(buckets, list):
            for b in buckets:
                if self._check_bucket_in_list(b, bucket_name, bucket_name_lower):
                    return True
        elif hasattr(buckets, "data"):
            bucket_list = buckets.data if hasattr(buckets, "data") else []
            for b in bucket_list:
                if self._check_bucket_in_list(b, bucket_name, bucket_name_lower):
                    return True
        return False

    def _try_create_bucket(
        self, client: Any, bucket_name: str, public: bool
    ) -> Optional[Exception]:
        """Try to create bucket with different methods."""
        try:
            if public:
                client.storage.create_bucket(bucket_name, options={"public": True})
            else:
                client.storage.create_bucket(bucket_name)
            return None
        except Exception:
            try:
                client.storage.create_bucket(bucket_name, public=public)
                return None
            except Exception:
                try:
                    client.storage.create_bucket(bucket_name)
                    return None
                except Exception as e3:
                    return e3

    def _get_bucket_creation_instructions(
        self, bucket_name: str, error: Optional[Exception]
    ) -> str:
        """Get helpful instructions for manual bucket creation."""
        return (
            f"Storage bucket '{bucket_name}' not found and could "
            f"not be created automatically.\n\n"
            f"Please create it manually in Supabase Dashboard:\n"
            f"1. Go to https://supabase.com/dashboard\n"
            f"2. Select your project\n"
            f"3. Navigate to Storage in the sidebar\n"
            f"4. Click 'New bucket'\n"
            f"5. Name: '{bucket_name}'\n"
            f"6. Check 'Public bucket' (if you want public access)\n"
            f"7. Click 'Create bucket'\n\n"
            f"Error: {str(error) if error else 'Unknown'}"
        )

    def ensure_bucket_exists(self, public: bool = True) -> bool:
        """Ensure storage bucket exists. Create if it doesn't."""
        client = get_supabase_client()
        bucket_name = self.bucket_name

        try:
            buckets = client.storage.list_buckets()
            logger.debug(f"list_buckets response: {buckets}, type: {type(buckets)}")

            if not buckets:
                logger.warning("list_buckets returned empty - assuming bucket exists")
                return True

            bucket_exists = self._find_bucket_in_response(buckets, bucket_name)
            logger.debug(f"bucket_exists check for '{bucket_name}': {bucket_exists}")

            if not bucket_exists:
                last_error = self._try_create_bucket(client, bucket_name, public)

                if last_error:
                    error_str = str(last_error).lower()
                    if any(x in error_str for x in ["already exists", "duplicate", "409", "400"]):
                        return True
                    raise HTTPException(
                        status_code=500,
                        detail=self._get_bucket_creation_instructions(bucket_name, last_error),
                    )
            return True
        except HTTPException:
            raise
        except Exception as e:
            error_str = str(e).lower()
            if "bucket not found" in error_str or "404" in error_str:
                raise HTTPException(
                    status_code=500,
                    detail=(
                        f"Storage bucket '{bucket_name}' not found.\n\n"
                        f"Please create it manually in Supabase Dashboard."
                    ),
                )
            return False

    def upload_file(
        self,
        file_content: bytes,
        filename: str,
        content_type: str = "audio/wav",
        user_id: Optional[str] = None,
    ) -> dict:
        """Upload a file to storage and return metadata."""
        client = get_supabase_client()

        # Ensure bucket exists
        self.ensure_bucket_exists()

        # Generate unique file path
        file_id = str(uuid.uuid4())
        file_ext = filename.rsplit(".", 1)[-1] if "." in filename else "wav"
        storage_path = f"{file_id}.{file_ext}"

        # Upload to Supabase Storage
        client.storage.from_(self.bucket_name).upload(
            storage_path, file_content, {"content-type": content_type}
        )

        # Get public URL
        public_url = client.storage.from_(self.bucket_name).get_public_url(storage_path)

        # Save metadata to database
        recording_data = {
            "id": file_id,
            "filename": filename,
            "storage_path": storage_path,
            "file_url": public_url,
            "content_type": content_type,
            "file_size": len(file_content),
        }
        if user_id:
            recording_data["user_id"] = user_id

        result = client.table("recordings").insert(recording_data).execute()

        # Return with consistent field names for API response
        response_data = dict(result.data[0]) if result.data else recording_data
        response_data["public_url"] = response_data.get("file_url", public_url)
        return response_data

    def upload_public_file(
        self,
        file_content: bytes,
        filename: str,
        content_type: str,
        folder: str = "public",
    ) -> str:
        """Upload a file to a public folder and return the URL."""
        client = get_supabase_client()
        self.ensure_bucket_exists()

        file_ext = filename.rsplit(".", 1)[-1] if "." in filename else ""
        storage_path = f"{folder}/{uuid.uuid4()}.{file_ext}"

        client.storage.from_(self.bucket_name).upload(
            storage_path, file_content, {"content-type": content_type}
        )

        public_url = client.storage.from_(self.bucket_name).get_public_url(storage_path)
        return str(public_url)

    def download_file(self, storage_path: str) -> bytes:
        """Download a file from storage."""
        client = get_supabase_client()
        file_data = client.storage.from_(self.bucket_name).download(storage_path)

        if isinstance(file_data, bytes):
            return file_data
        if hasattr(file_data, "read"):
            return bytes(file_data.read())
        if isinstance(file_data, dict) and "data" in file_data:
            return bytes(file_data["data"])
        raise HTTPException(status_code=500, detail="Unexpected response format from storage.")

    def delete_file(self, storage_path: str) -> bool:
        """Delete a file from storage."""
        client = get_supabase_client()
        client.storage.from_(self.bucket_name).remove([storage_path])
        return True

    def get_public_url(self, storage_path: str) -> str:
        """Get public URL for a file."""
        client = get_supabase_client()
        return str(client.storage.from_(self.bucket_name).get_public_url(storage_path))


# Singleton instance
storage_service = StorageService()
