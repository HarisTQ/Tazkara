-- Migration: Add transcription columns to recordings table
-- Required for final transcript assembly

-- Add transcribed_at timestamp
ALTER TABLE recordings ADD COLUMN IF NOT EXISTS transcribed_at TIMESTAMPTZ;

-- Add transcript column for final assembled text
ALTER TABLE recordings ADD COLUMN IF NOT EXISTS transcript TEXT;

-- Create index for transcribed_at
CREATE INDEX IF NOT EXISTS idx_recordings_transcribed_at ON recordings(transcribed_at);
