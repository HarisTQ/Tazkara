-- Create transcriptions table to store transcription data
-- This table stores the actual transcription text and metadata separate from history_log

CREATE TABLE IF NOT EXISTS public.transcriptions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    recording_id UUID NOT NULL REFERENCES public.recordings(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    transcript TEXT NOT NULL,
    confidence FLOAT,
    provider TEXT NOT NULL,
    language_code TEXT,
    detected_language TEXT,
    metadata JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create indexes for faster lookups
CREATE INDEX IF NOT EXISTS idx_transcriptions_recording_id ON public.transcriptions(recording_id);
CREATE INDEX IF NOT EXISTS idx_transcriptions_user_id ON public.transcriptions(user_id);
CREATE INDEX IF NOT EXISTS idx_transcriptions_created_at ON public.transcriptions(created_at DESC);

-- Add comment to table
COMMENT ON TABLE public.transcriptions IS 'Stores transcription data for recordings';
COMMENT ON COLUMN public.transcriptions.recording_id IS 'References recordings(id)';
COMMENT ON COLUMN public.transcriptions.user_id IS 'References auth.users(id)';
COMMENT ON COLUMN public.transcriptions.transcript IS 'The transcribed text';
COMMENT ON COLUMN public.transcriptions.confidence IS 'Confidence score (0-1)';
COMMENT ON COLUMN public.transcriptions.provider IS 'Transcription provider used (google, openai_whisper, etc)';
COMMENT ON COLUMN public.transcriptions.language_code IS 'Language code provided';
COMMENT ON COLUMN public.transcriptions.detected_language IS 'Auto-detected language';
COMMENT ON COLUMN public.transcriptions.metadata IS 'Additional metadata from provider';
