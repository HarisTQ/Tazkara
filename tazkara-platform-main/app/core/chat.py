"""Chat feature: AI-powered audio interaction system using OpenAI.

This feature enables users to interact with their meeting recordings through AI.
The assistant understands the user's intent and language to provide
context-aware, natural language responses.
"""
import os
from typing import Dict, List, Optional

from openai import OpenAI


class AudioChatAssistant:
    """AI assistant for interacting with audio recordings using OpenAI services."""

    def __init__(self, api_key: Optional[str] = None):
        """Initialize the OpenAI client.

        Args:
            api_key: OpenAI API key. If None, reads from OPENAI_API_KEY env var.
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError(
                "OpenAI API key not found. "
                "Set OPENAI_API_KEY environment variable or pass api_key."
            )
        self.client = OpenAI(api_key=self.api_key)
        self.conversation_history: List[Dict[str, str]] = []

    def transcribe_audio(self, audio_file_path: str, language: Optional[str] = None) -> str:
        """Transcribe audio file using OpenAI Whisper.

        Args:
            audio_file_path: Path to the audio file
            language: Optional language code (e.g., 'en', 'ur')

        Returns:
            Transcribed text
        """
        if not os.path.exists(audio_file_path):
            raise Exception(f"Audio file not found: {audio_file_path}")
        file_size = os.path.getsize(audio_file_path)
        if file_size == 0:
            raise Exception("Audio file is empty")

        try:
            with open(audio_file_path, "rb") as audio_file:
                whisper_language = language.split("-")[0] if language else None
                if whisper_language:
                    transcription = self.client.audio.transcriptions.create(
                        model="whisper-1", file=audio_file, language=whisper_language
                    )
                else:
                    transcription = self.client.audio.transcriptions.create(
                        model="whisper-1", file=audio_file
                    )
            transcript: str = str(transcription.text).strip()
            if not transcript:
                raise Exception("No speech detected in audio")
            return transcript
        except Exception as e:
            raise Exception(f"Failed to transcribe audio: {type(e).__name__}: {str(e)}")

    def process_query(self, query: str, transcript: str) -> str:
        """
        Processes a user's query against a transcript using a general-purpose AI prompt.

        Args:
            query: The user's natural language query.
            transcript: The transcript to process the query against.

        Returns:
            The AI's response in the detected language of the query.
        """
        if not transcript:
            raise ValueError("No transcript available to process the query.")
        if not query:
            raise ValueError("Query cannot be empty.")

        system_prompt = f"""You are a multilingual assistant that analyzes transcripts.

**ABSOLUTE #1 RULE - SCRIPT MATCHING:**
You MUST respond using the EXACT SAME alphabet/script as the user's message.

STRICT SCRIPT DETECTION:
- Roman Urdu = Urdu/Hindi written in ENGLISH LETTERS (a-z)
  Examples: "kya hai", "mujhe btao", "is audio mn kia hy", "ye kya hai"
- If user types with English letters (a-z) but the words are Urdu → RESPOND IN ROMAN URDU
- NEVER use اردو script (Arabic letters) when user writes in Roman Urdu
- NEVER use हिंदी script (Devanagari) when user writes in Roman Urdu

**EXAMPLES:**
User: "is audio mn kia hy" → You MUST reply in Roman Urdu like: "Is audio mein..."
User: "mujhe summary btao" → You MUST reply in Roman Urdu like: "Is recording ki summary ye hai..."
User: "یہ کیا ہے" → Reply in Urdu script (اردو)
User: "What is this about?" → Reply in English

**WRONG (DO NOT DO THIS):**
- User writes "kya hai" → You reply "یہ ہے..." ❌ WRONG!
- User writes "btao" → You reply "بتاتا ہوں..." ❌ WRONG!

**CORRECT:**
- User writes "kya hai" → You reply "Ye hai..." ✓ CORRECT!
- User writes "btao" → You reply "Main btata hun..." ✓ CORRECT!

**Task:**
1. FIRST: Detect if user used English letters (a-z) or native script
2. If English letters but Urdu/Hindi words → Respond in Roman Urdu using English letters
3. Analyze the transcript for the answer (all answers must come from transcript only)
4. If answer not found, say so in the SAME script as user's query

**Transcript for Analysis:**
---
{transcript}
---
"""
        # Build message history including the system prompt and previous turns
        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(self.conversation_history)
        messages.append({"role": "user", "content": query})

        try:
            response = self.client.chat.completions.create(
                model="gpt-4",
                messages=messages,  # type: ignore
                temperature=0.7,
            )
            answer = response.choices[0].message.content or ""

            # Add the current interaction to history for context in subsequent turns
            self.conversation_history.append({"role": "user", "content": query})
            self.conversation_history.append({"role": "assistant", "content": answer})

            return answer
        except Exception as e:
            raise Exception(f"Failed to process query: {str(e)}")

    def reset_conversation(self) -> None:
        """Reset conversation history."""
        self.conversation_history = []

    def get_conversation_history(self) -> List[Dict[str, str]]:
        """Get the full conversation history."""
        return self.conversation_history
