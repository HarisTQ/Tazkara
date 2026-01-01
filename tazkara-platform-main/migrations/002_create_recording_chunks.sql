-- Migration: Create recording_chunks table for streaming uploads
-- This table stores metadata for audio chunks uploaded during a recording session

-- Add session-related columns to recordings table
ALTER TABLE recordings ADD COLUMN IF NOT EXISTS session_id UUID;
ALTER TABLE recordings ADD COLUMN IF NOT EXISTS status TEXT DEFAULT 'active';
ALTER TABLE recordings ADD COLUMN IF NOT EXISTS total_chunks INTEGER DEFAULT 0;
ALTER TABLE recordings ADD COLUMN IF NOT EXISTS total_duration_ms BIGINT DEFAULT 0;
ALTER TABLE recordings ADD COLUMN IF NOT EXISTS completed_at TIMESTAMPTZ;

-- Create recording_chunks table
CREATE TABLE IF NOT EXISTS recording_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    recording_id UUID NOT NULL REFERENCES recordings(id) ON DELETE CASCADE,
    chunk_number INTEGER NOT NULL,
    storage_path TEXT NOT NULL,
    file_url TEXT,
    file_size BIGINT,
    content_type TEXT DEFAULT 'audio/m4a',
    duration_ms INTEGER,
    status TEXT DEFAULT 'uploaded',  -- uploaded, queued, transcribing, transcribed, failed
    transcription_job_id UUID,
    transcript TEXT,
    error_message TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    -- Ensure unique chunk numbers per recording
    CONSTRAINT unique_chunk_per_recording UNIQUE (recording_id, chunk_number)
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_recording_chunks_recording_id ON recording_chunks(recording_id);
CREATE INDEX IF NOT EXISTS idx_recording_chunks_status ON recording_chunks(status);
CREATE INDEX IF NOT EXISTS idx_recordings_session_id ON recordings(session_id);
CREATE INDEX IF NOT EXISTS idx_recordings_status ON recordings(status);

-- Add RLS policies (if RLS is enabled)
ALTER TABLE recording_chunks ENABLE ROW LEVEL SECURITY;

-- Policy: Users can only see their own chunks (via recording ownership)
CREATE POLICY "Users can view own recording chunks" ON recording_chunks
    FOR SELECT
    USING (
        recording_id IN (
            SELECT id FROM recordings WHERE user_id = auth.uid()
        )
    );

-- Policy: Users can insert chunks for their own recordings
CREATE POLICY "Users can insert own recording chunks" ON recording_chunks
    FOR INSERT
    WITH CHECK (
        recording_id IN (
            SELECT id FROM recordings WHERE user_id = auth.uid()
        )
    );

-- Policy: Service role can do everything
CREATE POLICY "Service role full access on chunks" ON recording_chunks
    FOR ALL
    USING (auth.role() = 'service_role');
