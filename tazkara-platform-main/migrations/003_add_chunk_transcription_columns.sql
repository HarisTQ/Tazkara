-- Migration: Add missing transcription columns to recording_chunks table
-- Required for Celery transcription worker

-- Add transcribed_at timestamp
ALTER TABLE recording_chunks ADD COLUMN IF NOT EXISTS transcribed_at TIMESTAMPTZ;

-- Add transcription provider tracking
ALTER TABLE recording_chunks ADD COLUMN IF NOT EXISTS transcription_provider TEXT;

-- Add transcription confidence score
ALTER TABLE recording_chunks ADD COLUMN IF NOT EXISTS transcription_confidence FLOAT DEFAULT 0.0;

-- Rename error_message to error (to match code expectations)
-- First add new column, then migrate data if exists
ALTER TABLE recording_chunks ADD COLUMN IF NOT EXISTS error TEXT;

-- Copy existing error_message data to error column (if any)
UPDATE recording_chunks SET error = error_message WHERE error_message IS NOT NULL AND error IS NULL;

-- Create index for transcribed_at for efficient queries
CREATE INDEX IF NOT EXISTS idx_recording_chunks_transcribed_at ON recording_chunks(transcribed_at);
