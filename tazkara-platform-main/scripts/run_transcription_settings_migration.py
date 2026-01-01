#!/usr/bin/env python3
"""
Run database migration to add transcription settings to profiles table.

This migration adds:
- transcription_provider: User's preferred provider (openai, google, etc.)
- transcription_api_key: User's API key for the provider

NOTE: Run this SQL in Supabase SQL Editor.
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# Load environment variables
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = (
    os.getenv("SUPABASE_SERVICE_KEY")
    or os.getenv("SUPABASE_SERVCE_KEY")
    or os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    or os.getenv("SUPABASE_KEY")
)

if not SUPABASE_URL or not SUPABASE_KEY:
    print("ERROR: SUPABASE_URL and SUPABASE_SERVICE_KEY must be set in .env file")
    sys.exit(1)

print("=" * 70)
print("DATABASE MIGRATION - Add transcription settings to profiles")
print("=" * 70)
print(f"\nSupabase URL: {SUPABASE_URL}")
print("\n⚠️  IMPORTANT: Run this SQL in Supabase SQL Editor.")
print("\n" + "=" * 70)
print("\nMIGRATION SQL:")
print("=" * 70)
print("\nCopy and paste the following SQL into Supabase SQL Editor:\n")

# Read the migration SQL file
migration_file = Path(__file__).parent / "migration_add_transcription_settings.sql"
try:
    with open(migration_file, "r") as f:
        MIGRATION_SQL = f.read()
    print(MIGRATION_SQL)
except FileNotFoundError:
    print(f"ERROR: Migration file not found: {migration_file}")
    sys.exit(1)

print("\n" + "=" * 70)
print("\nINSTRUCTIONS:")
print("=" * 70)
print("\n1. Go to https://supabase.com/dashboard")
print("2. Select your project")
print("3. Navigate to 'SQL Editor' in the sidebar")
print("4. Click 'New query'")
print("5. Copy and paste the SQL above")
print("6. Click 'Run' (or press Cmd/Ctrl + Enter)")
print("7. Verify the migration succeeded")
print("\n" + "=" * 70)
print("\nWHAT THIS MIGRATION DOES:")
print("=" * 70)
print("\n✓ Adds 'transcription_provider' column to profiles table")
print("  - Stores user's preferred provider (openai, google, assemblyai, uplift, gemini)")
print("\n✓ Adds 'transcription_api_key' column to profiles table")
print("  - Stores user's API key for the selected provider")
print("\n✓ Creates index for faster lookups")
print("\n" + "=" * 70)

# Try to verify the column existence
try:
    from supabase import create_client

    client = create_client(SUPABASE_URL, SUPABASE_KEY)

    print("\nVerifying current database state...")
    try:
        result = (
            client.table("profiles")
            .select("transcription_provider, transcription_api_key")
            .limit(1)
            .execute()
        )
        print("✓ Columns already exist in 'profiles' table")
        print("  (Migration may have already been run)")
    except Exception as e:
        if "column" in str(e).lower():
            print("⚠ Columns do not exist yet")
            print("  → Please run the migration SQL above")
        else:
            print(f"⚠ Could not verify: {e}")
except Exception as e:
    print(f"⚠ Could not verify connection: {e}")

print("\n" + "=" * 70)
print("\nAPI ENDPOINTS AFTER MIGRATION:")
print("=" * 70)
print("\n• GET  /api/auth/user/transcription-settings")
print("  → Get user's transcription settings")
print("\n• PUT  /api/auth/user/transcription-settings")
print("  → Update provider and/or API key")
print("\n• DELETE /api/auth/user/transcription-settings")
print("  → Clear settings (use system defaults)")
print("\n" + "=" * 70)
