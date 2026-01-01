-- Migration: Add transcription settings to profiles table
-- This allows users to configure their own transcription provider and API key

-- Add transcription_provider column
ALTER TABLE profiles
ADD COLUMN IF NOT EXISTS transcription_provider TEXT;

-- Add transcription_api_key column (encrypted in production)
ALTER TABLE profiles
ADD COLUMN IF NOT EXISTS transcription_api_key TEXT;

-- Add comment for documentation
COMMENT ON COLUMN profiles.transcription_provider IS 'User preferred transcription provider (openai, google, assemblyai, uplift, gemini)';
COMMENT ON COLUMN profiles.transcription_api_key IS 'User API key for transcription provider (should be encrypted)';

-- Create index for faster lookups
CREATE INDEX IF NOT EXISTS idx_profiles_transcription_provider
ON profiles(transcription_provider)
WHERE transcription_provider IS NOT NULL;
