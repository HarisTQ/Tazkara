#!/usr/bin/env python3
"""
Run database migration to create transcriptions table.
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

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

if not SUPABASE_URL or not SUPABASE_KEY:
    print("ERROR: SUPABASE_URL and SUPABASE_SERVICE_KEY must be set in .env file")
    sys.exit(1)

print("=" * 70)
print("DATABASE MIGRATION - Create transcriptions table")
print("=" * 70)
print(f"\nSupabase URL: {SUPABASE_URL}")
print("\n⚠️  IMPORTANT: Supabase Python client doesn't support direct SQL execution.")
print("   You need to run the migration SQL manually in Supabase SQL Editor.")
print("\n" + "=" * 70)
print("\nMIGRATION SQL:")
print("=" * 70)
print("\nCopy and paste the following SQL into Supabase SQL Editor:\n")

# Read the migration SQL file
migration_file = Path(__file__).parent / "migration_create_transcriptions_table.sql"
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
print("\n✓ Creates 'transcriptions' table")
print("✓ Sets up foreign keys to recordings and users")
print("✓ Creates indexes for faster lookups")
print("✓ NO RLS policies (as requested)")
print("\n" + "=" * 70)

# Try to verify the table structure (read-only operation)
try:
    from supabase import create_client

    client = create_client(SUPABASE_URL, SUPABASE_KEY)

    print("\nVerifying current database state...")
    # Try to query the transcriptions table to see if it exists
    try:
        result = client.table("transcriptions").select("id").limit(1).execute()
        print("✓ Table 'transcriptions' already exists")
        print("  (Migration may have already been run)")
    except Exception as e:
        print("⚠ Table 'transcriptions' does not exist yet", e)
        print("  → Please run the migration SQL above", e)
except Exception as e:
    print(f"⚠ Could not verify connection: {e}")

print("\n" + "=" * 70)
print("\nAfter running the migration:")
print("=" * 70)
print("\n1. Restart the application server")
print("2. Test the transcription endpoint")
print("3. Verify transcriptions are saved to database")
print("4. Check history API returns full_text field")
print("\n" + "=" * 70)
