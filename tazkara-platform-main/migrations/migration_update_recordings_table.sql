
-- Step 1: Add new columns for storage metadata (one at a time for PostgreSQL compatibility)
ALTER TABLE recordings ADD COLUMN IF NOT EXISTS storage_path TEXT;
ALTER TABLE recordings ADD COLUMN IF NOT EXISTS file_url TEXT;
ALTER TABLE recordings ADD COLUMN IF NOT EXISTS file_size BIGINT;
ALTER TABLE recordings ADD COLUMN IF NOT EXISTS content_type TEXT DEFAULT 'audio/wav';
ALTER TABLE recordings ADD COLUMN IF NOT EXISTS content BYTEA;

-- Step 2: Make content column nullable (we use Supabase Storage instead)
ALTER TABLE recordings ALTER COLUMN content DROP NOT NULL;

-- Step 3: Create indexes for faster lookups
CREATE INDEX IF NOT EXISTS idx_recordings_storage_path ON recordings(storage_path);
CREATE INDEX IF NOT EXISTS idx_recordings_file_url ON recordings(file_url);
