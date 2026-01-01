"""
Example usage of the Transcription Orchestrator.

This script demonstrates how to use the orchestrator to transcribe audio
with different providers and configurations.
"""

from transcription_orchestrator import (
    TranscriptionOrchestrator,
    TranscriptionProvider,
    get_available_providers,
    get_provider_info,
)


def example_list_providers():
    """Example: List all available providers."""
    print("=" * 60)
    print("Example 1: List Available Providers")
    print("=" * 60)

    available = get_available_providers()
    print(f"Available providers: {available}")
    print()

    all_info = get_provider_info()
    print("Provider information:")
    for provider, info in all_info.items():
        status = "✅ Available" if info["available"] else "❌ Not configured"
        print(f"  - {provider}: {status} ({info['supported_languages_count']} languages)")
    print()


def example_basic_transcription(audio_file: str):
    """Example: Basic transcription with default provider."""
    print("=" * 60)
    print("Example 2: Basic Transcription (Default Provider)")
    print("=" * 60)

    orchestrator = TranscriptionOrchestrator()

    try:
        result = orchestrator.transcribe(audio_file)
        print(f"Provider used: {result.provider}")
        print(f"Transcript: {result.transcript}")
        print(f"Language: {result.language_name} ({result.detected_language})")
        print(f"Confidence: {result.confidence}")
        print()
    except Exception as e:
        print(f"Error: {e}")
        print()


def example_transcription_with_language(audio_file: str, language: str = "ur-PK"):
    """Example: Transcription with specific language."""
    print("=" * 60)
    print(f"Example 3: Transcription with Language Hint ({language})")
    print("=" * 60)

    orchestrator = TranscriptionOrchestrator()

    try:
        result = orchestrator.transcribe(audio_file, language_code=language)
        print(f"Provider used: {result.provider}")
        print(f"Transcript: {result.transcript}")
        print(f"Language: {result.language_name}")
        print(f"Confidence: {result.confidence}")
        print()
    except Exception as e:
        print(f"Error: {e}")
        print()


def example_transcription_with_auto_detect(audio_file: str, region: str = "asia-south"):
    """Example: Transcription with auto-detection."""
    print("=" * 60)
    print(f"Example 4: Auto-Detection with Region Hint ({region})")
    print("=" * 60)

    orchestrator = TranscriptionOrchestrator()

    try:
        result = orchestrator.transcribe(audio_file, auto_detect=True, region=region)
        print(f"Provider used: {result.provider}")
        print(f"Detected language: {result.language_name} ({result.detected_language})")
        print(f"Transcript: {result.transcript}")
        print(f"Confidence: {result.confidence}")
        print()
    except Exception as e:
        print(f"Error: {e}")
        print()


def example_transcription_with_specific_provider(audio_file: str, provider: str = "google"):
    """Example: Transcription with specific provider."""
    print("=" * 60)
    print(f"Example 5: Transcription with Specific Provider ({provider})")
    print("=" * 60)

    orchestrator = TranscriptionOrchestrator()

    try:
        provider_enum = TranscriptionProvider(provider)
        result = orchestrator.transcribe(
            audio_file,
            provider=provider_enum,
            auto_fallback=False,  # Don't fallback to other providers
        )
        print(f"Provider used: {result.provider}")
        print(f"Transcript: {result.transcript}")
        print(f"Language: {result.language_name}")
        print(f"Confidence: {result.confidence}")
        print()
    except ValueError as e:
        print(f"Provider error: {e}")
        print()
    except Exception as e:
        print(f"Transcription error: {e}")
        print()


def example_language_detection(audio_file: str):
    """Example: Language detection only."""
    print("=" * 60)
    print("Example 6: Language Detection")
    print("=" * 60)

    orchestrator = TranscriptionOrchestrator()

    try:
        detected_lang = orchestrator.detect_language(audio_file)
        print(f"Detected language code: {detected_lang}")
        print()
    except Exception as e:
        print(f"Error: {e}")
        print()


def example_with_fallback(audio_file: str):
    """Example: Transcription with auto-fallback."""
    print("=" * 60)
    print("Example 7: Auto-Fallback to Available Providers")
    print("=" * 60)

    orchestrator = TranscriptionOrchestrator()

    try:
        # Try with a provider that might not be available
        result = orchestrator.transcribe(
            audio_file,
            provider=TranscriptionProvider.OPENAI_WHISPER,
            auto_fallback=True,  # Will fallback to Google if Whisper is not available
        )
        print(f"Provider used: {result.provider}")
        print(f"Transcript: {result.transcript}")
        print(f"Language: {result.language_name}")
        print(f"Confidence: {result.confidence}")
        print()
    except Exception as e:
        print(f"Error: {e}")
        print()


def main():
    """Run all examples."""
    print("\n" + "=" * 60)
    print("TRANSCRIPTION ORCHESTRATOR - USAGE EXAMPLES")
    print("=" * 60 + "\n")

    # Example 1: List providers
    example_list_providers()

    # Check if we have an audio file to test with
    import os

    test_files = ["downloaded_audio.wav", "korean_audio.wav", "temp_recordings/test.wav"]
    audio_file = None

    for file in test_files:
        if os.path.exists(file):
            audio_file = file
            break

    if not audio_file:
        print("⚠️  No audio file found for transcription examples.")
        print("   Place an audio file (e.g., 'test_audio.wav') in the current directory.")
        print("   Skipping transcription examples.\n")
        return

    print(f"Using audio file: {audio_file}\n")

    # Example 2: Basic transcription
    example_basic_transcription(audio_file)

    # Example 3: Transcription with language hint
    example_transcription_with_language(audio_file, "en-US")

    # Example 4: Auto-detection
    example_transcription_with_auto_detect(audio_file, "asia-south")

    # Example 5: Specific provider
    example_transcription_with_specific_provider(audio_file, "google")

    # Example 6: Language detection
    example_language_detection(audio_file)

    # Example 7: Auto-fallback
    example_with_fallback(audio_file)

    print("=" * 60)
    print("All examples completed!")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
