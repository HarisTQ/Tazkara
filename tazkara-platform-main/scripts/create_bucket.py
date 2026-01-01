#!/usr/bin/env python3
"""
Helper script to create the Supabase Storage bucket for recordings.
Run this script once to create the bucket if it doesn't exist.
"""

import os
import sys
from pathlib import Path
from typing import Any, List

from dotenv import load_dotenv
from supabase import create_client

# Load environment variables
env_path = Path(__file__).parent / ".env"
load_dotenv(dotenv_path=env_path)

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = (
    os.getenv("SUPABASE_SERVICE_KEY")
    or os.getenv("SUPABASE_SERVCE_KEY")
    or os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    or os.getenv("SUPABASE_KEY")
)
BUCKET_NAME = "recordings"


def print_manual_creation_instructions() -> None:
    """Print instructions for manually creating the bucket."""
    print("\nPlease create the bucket manually in Supabase Dashboard:")
    print("1. Go to https://supabase.com/dashboard")
    print("2. Select your project")
    print("3. Navigate to Storage in the sidebar")
    print("4. Click 'New bucket'")
    print(f"5. Name: '{BUCKET_NAME}'")
    print("6. Check 'Public bucket'")
    print("7. Click 'Create bucket'")


def extract_bucket_name(bucket: Any) -> str:
    """Extract bucket name from various bucket response formats."""
    if isinstance(bucket, dict):
        return str(bucket.get("name", ""))
    elif hasattr(bucket, "name"):
        return str(bucket.name)  # type: ignore[attr-defined]
    else:
        return str(bucket)


def get_bucket_names_from_response(buckets: Any) -> List[str]:
    """Extract bucket names from various response formats."""
    bucket_names = []

    if isinstance(buckets, list):
        bucket_names = [extract_bucket_name(b) for b in buckets]
    elif hasattr(buckets, "data"):
        bucket_list = buckets.data if hasattr(buckets, "data") else []
        bucket_names = [extract_bucket_name(b) for b in bucket_list]

    return bucket_names


def try_create_bucket_method1(client: Any, bucket_name: str) -> bool:
    """Try creating bucket with options dict."""
    try:
        client.storage.create_bucket(bucket_name, options={"public": True})
        print(f"✓ Bucket '{bucket_name}' created successfully (method 1)")
        return True
    except Exception as e:
        print(f"Method 1 failed: {e}")
        return False


def try_create_bucket_method2(client: Any, bucket_name: str) -> bool:
    """Try creating bucket with public parameter."""
    try:
        # type: ignore[call-arg]
        client.storage.create_bucket(bucket_name, public=True)
        print(f"✓ Bucket '{bucket_name}' created successfully (method 2)")
        return True
    except Exception as e:
        print(f"Method 2 failed: {e}")
        return False


def try_create_bucket_method3(client: Any, bucket_name: str) -> bool:
    """Try creating bucket without parameters."""
    try:
        client.storage.create_bucket(bucket_name)
        print(f"✓ Bucket '{bucket_name}' created successfully (method 3)")
        return True
    except Exception as e:
        print(f"Method 3 failed: {e}")
        return False


if not SUPABASE_URL or not SUPABASE_KEY:
    print("ERROR: SUPABASE_URL and SUPABASE_SERVICE_KEY must be set in .env file")
    sys.exit(1)

print(f"Connecting to Supabase: {SUPABASE_URL}")
client = create_client(SUPABASE_URL, SUPABASE_KEY)

# List existing buckets
print("\nChecking existing buckets...")
try:
    buckets = client.storage.list_buckets()
    bucket_names = get_bucket_names_from_response(buckets)
    print(f"Existing buckets: {bucket_names}")

    if BUCKET_NAME in bucket_names:
        print(f"\n✓ Bucket '{BUCKET_NAME}' already exists!")
        sys.exit(0)
except Exception as e:
    print(f"Warning: Could not list buckets: {e}")

# Try to create the bucket
print(f"\nCreating bucket '{BUCKET_NAME}'...")
try:
    # Try three different methods
    if try_create_bucket_method1(client, BUCKET_NAME):
        sys.exit(0)
    if try_create_bucket_method2(client, BUCKET_NAME):
        sys.exit(0)
    if try_create_bucket_method3(client, BUCKET_NAME):
        sys.exit(0)

    # All methods failed
    print("\n✗ All creation methods failed")
    print_manual_creation_instructions()
    sys.exit(1)

except Exception as e:
    error_str = str(e).lower()
    if "already exists" in error_str or "409" in error_str:
        print(f"✓ Bucket '{BUCKET_NAME}' already exists!")
        sys.exit(0)
    elif "403" in error_str or "forbidden" in error_str:
        print("\n✗ ERROR: Permission denied. You may need to create the bucket manually.")
        print_manual_creation_instructions()
        sys.exit(1)
    else:
        print(f"\n✗ ERROR: Failed to create bucket: {e}")
        print_manual_creation_instructions()
        sys.exit(1)
