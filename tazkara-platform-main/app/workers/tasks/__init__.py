"""
Task handlers for background job processing.

Two task systems available:
1. transcribe_chunk_handler - Simple Redis worker handler
2. transcribe_chunk - Celery task for parallel processing
"""

from app.workers.tasks.celery_transcription import assemble_transcript, transcribe_chunk
from app.workers.tasks.transcription import transcribe_chunk_handler

__all__ = [
    "transcribe_chunk_handler",
    "transcribe_chunk",
    "assemble_transcript",
]
