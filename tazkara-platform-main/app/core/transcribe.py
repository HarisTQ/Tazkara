import os
import re
import wave
from typing import Any, Dict, List, Optional, Union

from google.cloud.speech_v1 import RecognitionAudio, RecognitionConfig, SpeechClient

# Global client for backward compatibility (optional, can be None)
# If credentials are provided to functions, they'll create their own client
_global_client: Optional[SpeechClient] = None

try:
    # Try to initialize global client with default credentials
    _global_client = SpeechClient.from_service_account_file(
        os.path.join(os.getcwd(), "windy-nova-471104-p8-d094fdffa8e8.json")
    )
except Exception:  # nosec B110
    # No default credentials available, will require user to provide
    pass


def _get_client(client: Optional[SpeechClient] = None) -> SpeechClient:
    """Get SpeechClient instance - provided client or global default."""
    if client is not None:
        return client
    if _global_client is not None:
        return _global_client
    raise ValueError(
        "No Google Cloud credentials provided. "
        "Either provide a SpeechClient instance or set up default credentials."
    )


CHUNK_DURATION_SECONDS = 60  # Max for synchronous recognize


# Comprehensive language codes supported by Google Cloud Speech-to-Text
SUPPORTED_LANGUAGES: Dict[str, str] = {
    # Major World Languages
    "en-US": "English (United States)",
    "en-GB": "English (United Kingdom)",
    "en-AU": "English (Australia)",
    "en-CA": "English (Canada)",
    "en-IN": "English (India)",
    "es-ES": "Spanish (Spain)",
    "es-MX": "Spanish (Mexico)",
    "es-US": "Spanish (United States)",
    "fr-FR": "French (France)",
    "fr-CA": "French (Canada)",
    "de-DE": "German (Germany)",
    "it-IT": "Italian (Italy)",
    "pt-BR": "Portuguese (Brazil)",
    "pt-PT": "Portuguese (Portugal)",
    "ru-RU": "Russian (Russia)",
    "zh-CN": "Chinese, Mandarin (Simplified, China)",
    "zh-TW": "Chinese, Mandarin (Traditional, Taiwan)",
    "ja-JP": "Japanese (Japan)",
    "ko-KR": "Korean (South Korea)",
    # South Asian Languages
    "ur-PK": "Urdu (Pakistan)",
    "ur-IN": "Urdu (India)",
    "hi-IN": "Hindi (India)",
    "bn-IN": "Bengali (India)",
    "bn-BD": "Bengali (Bangladesh)",
    "ta-IN": "Tamil (India)",
    "te-IN": "Telugu (India)",
    "mr-IN": "Marathi (India)",
    "gu-IN": "Gujarati (India)",
    "kn-IN": "Kannada (India)",
    "ml-IN": "Malayalam (India)",
    "pa-IN": "Punjabi (India)",
    "si-LK": "Sinhala (Sri Lanka)",
    "ne-NP": "Nepali (Nepal)",
    # Middle Eastern Languages
    "ar-SA": "Arabic (Saudi Arabia)",
    "ar-AE": "Arabic (United Arab Emirates)",
    "ar-EG": "Arabic (Egypt)",
    "he-IL": "Hebrew (Israel)",
    "fa-IR": "Persian (Iran)",
    "tr-TR": "Turkish (Turkey)",
    # European Languages
    "nl-NL": "Dutch (Netherlands)",
    "pl-PL": "Polish (Poland)",
    "cs-CZ": "Czech (Czech Republic)",
    "sv-SE": "Swedish (Sweden)",
    "da-DK": "Danish (Denmark)",
    "fi-FI": "Finnish (Finland)",
    "no-NO": "Norwegian (Norway)",
    "uk-UA": "Ukrainian (Ukraine)",
    "el-GR": "Greek (Greece)",
    "ro-RO": "Romanian (Romania)",
    "hu-HU": "Hungarian (Hungary)",
    "sk-SK": "Slovak (Slovakia)",
    "bg-BG": "Bulgarian (Bulgaria)",
    "hr-HR": "Croatian (Croatia)",
    "sr-RS": "Serbian (Serbia)",
    # Southeast Asian Languages
    "th-TH": "Thai (Thailand)",
    "vi-VN": "Vietnamese (Vietnam)",
    "id-ID": "Indonesian (Indonesia)",
    "ms-MY": "Malay (Malaysia)",
    "fil-PH": "Filipino (Philippines)",
    "km-KH": "Khmer (Cambodia)",
    # African Languages
    "af-ZA": "Afrikaans (South Africa)",
    "zu-ZA": "Zulu (South Africa)",
    "sw-KE": "Swahili (Kenya)",
    "am-ET": "Amharic (Ethiopia)",
    # Other Languages
    "ca-ES": "Catalan (Spain)",
    "eu-ES": "Basque (Spain)",
    "gl-ES": "Galician (Spain)",
    "is-IS": "Icelandic (Iceland)",
    "lv-LV": "Latvian (Latvia)",
    "lt-LT": "Lithuanian (Lithuania)",
    "mk-MK": "Macedonian (North Macedonia)",
    "sl-SI": "Slovenian (Slovenia)",
}


def get_language_name(language_code: str) -> str:
    """Get the full name of a language from its code."""
    return SUPPORTED_LANGUAGES.get(language_code, f"Unknown ({language_code})")


def _detect_language_from_text(text: str) -> Optional[str]:
    """
    Detect the actual language from transcript text.

    This helps correct acoustic-based detection when a speaker has
    an accent (e.g., Pakistani accent speaking English might be
    detected as Urdu acoustically, but text is clearly English).

    Args:
        text: The transcribed text

    Returns:
        Language code if detected with high confidence, None otherwise
    """
    if not text or not text.strip():
        return None

    # Count different script types
    urdu_arabic_chars = len(re.findall(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]", text))
    latin_chars = len(re.findall(r"[a-zA-Z]", text))
    chinese_chars = len(re.findall(r"[\u4E00-\u9FFF]", text))
    korean_chars = len(re.findall(r"[\uAC00-\uD7AF]", text))
    japanese_chars = len(re.findall(r"[\u3040-\u309F\u30A0-\u30FF]", text))
    hindi_chars = len(re.findall(r"[\u0900-\u097F]", text))

    # All language scripts combined
    all_scripts_pattern = (
        r"[a-zA-Z\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF"
        r"\u4E00-\u9FFF\uAC00-\uD7AF\u3040-\u309F\u30A0-\u30FF\u0900-\u097F]"
    )
    total_chars = len(re.findall(all_scripts_pattern, text))

    if total_chars < 5:  # Too short to determine
        return None

    # Calculate percentages
    if latin_chars > 0:
        latin_pct = latin_chars / total_chars
        if latin_pct > 0.8:  # 80%+ Latin characters = likely English
            return "en-US"

    if urdu_arabic_chars > 0:
        urdu_pct = urdu_arabic_chars / total_chars
        if urdu_pct > 0.8:  # 80%+ Urdu/Arabic script = likely Urdu or Arabic
            return "ur-PK"  # Default to Urdu for now

    if chinese_chars > 0:
        chinese_pct = chinese_chars / total_chars
        if chinese_pct > 0.8:
            return "zh-CN"

    if korean_chars > 0:
        korean_pct = korean_chars / total_chars
        if korean_pct > 0.8:
            return "ko-KR"

    if japanese_chars > 0:
        japanese_pct = japanese_chars / total_chars
        if japanese_pct > 0.8:
            return "ja-JP"

    if hindi_chars > 0:
        hindi_pct = hindi_chars / total_chars
        if hindi_pct > 0.8:
            return "hi-IN"

    return None  # Cannot determine with confidence


def get_all_language_codes() -> List[str]:
    """Get a list of all supported language codes."""
    return list(SUPPORTED_LANGUAGES.keys())


def detect_language(
    file_path: str, region: Optional[str] = None, client: Optional[SpeechClient] = None
) -> str:
    """
    Detect the language of an audio file.

    This is a quick detection that returns the language code.
    Use this before transcription for better accuracy.

    Args:
        file_path: Path to the WAV audio file
        region: Optional region hint (e.g., "asia-east", "asia-south")
        client: Optional SpeechClient instance (uses default if not provided)

    Returns:
        Language code (e.g., "ko-KR", "ur-PK", "en-US")

    Example:
        detected_lang = detect_language("audio.wav")
        # Then use for transcription
        result = transcribe("audio.wav", language_code=detected_lang)
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Audio file not found: {file_path}")

    # Get client instance
    speech_client = _get_client(client)

    # Use a small sample for quick detection (first 5 seconds)
    with wave.open(file_path, "rb") as wf:
        sample_rate = wf.getframerate()
        total_frames = wf.getnframes()

        # Read first 5 seconds or entire file if shorter
        frames_to_read = min(5 * sample_rate, total_frames)
        audio_bytes = wf.readframes(frames_to_read)

        audio = RecognitionAudio(content=audio_bytes)

        # Configure with comprehensive language alternatives for accurate detection
        # Urdu as default, but with many alternatives for true auto-detection
        if region == "asia-east":
            primary = "ko-KR"
            alternatives = ["ja-JP", "zh-CN", "en-US", "ur-PK", "hi-IN", "ar-SA", "es-ES"]
        elif region == "asia-south":
            primary = "hi-IN"
            alternatives = ["ur-PK", "bn-IN", "en-US", "ar-SA", "es-ES", "fr-FR"]
        elif region == "middle-east":
            primary = "ar-SA"
            alternatives = ["fa-IR", "tr-TR", "en-US", "ur-PK", "hi-IN", "es-ES"]
        elif region == "europe":
            primary = "en-US"
            alternatives = ["es-ES", "fr-FR", "de-DE", "ur-PK", "it-IT", "ru-RU"]
        else:
            # Global default - English as primary for unbiased detection
            # Urdu as first alternative ensures it's detected when spoken
            primary = "en-US"
            alternatives = [
                "ur-PK",  # Urdu - first alternative
                "hi-IN",  # Hindi
                "ar-SA",  # Arabic
                "es-ES",  # Spanish
                "fr-FR",  # French
                "de-DE",  # German
                "ja-JP",  # Japanese
                "ko-KR",  # Korean
                "zh-CN",  # Chinese
                "pt-BR",  # Portuguese
            ]

        config = RecognitionConfig(
            encoding=RecognitionConfig.AudioEncoding.LINEAR16,
            sample_rate_hertz=sample_rate,
            language_code=primary,
            alternative_language_codes=alternatives,
        )

        # Quick recognition to detect language
        response = speech_client.recognize(config=config, audio=audio)

        # Get detected language from response
        if response.results:
            for result in response.results:
                if hasattr(result.alternatives[0], "language_code"):
                    return str(result.alternatives[0].language_code)

        # Fallback to primary language
        return primary


def _get_region_languages(region: Optional[str]) -> tuple[str, List[str]]:
    """
    Get primary and alternative languages based on region hint.

    Provides comprehensive alternatives for accurate auto-detection.
    """
    # Comprehensive language list for accurate auto-detection
    if region == "asia-east":
        return "ko-KR", ["ja-JP", "zh-CN", "en-US", "ur-PK", "hi-IN", "ar-SA", "es-ES"]
    elif region == "asia-south":
        return "hi-IN", ["ur-PK", "bn-IN", "en-US", "ar-SA", "es-ES", "fr-FR"]
    elif region == "middle-east":
        return "ar-SA", ["fa-IR", "tr-TR", "en-US", "ur-PK", "hi-IN", "es-ES"]
    elif region == "europe":
        return "en-US", ["es-ES", "fr-FR", "de-DE", "ur-PK", "it-IT", "ru-RU"]
    else:
        # Global default - English as primary for unbiased detection
        # Include East Asian languages early for better detection
        return "en-US", [
            "ko-KR",  # Korean - moved up for better detection
            "ja-JP",  # Japanese
            "zh-CN",  # Chinese
            "ur-PK",  # Urdu
            "hi-IN",  # Hindi
            "ar-SA",  # Arabic
            "es-ES",  # Spanish
            "fr-FR",  # French
            "de-DE",  # German
            "pt-BR",  # Portuguese
        ]


def _create_recognition_config(
    sample_rate: int,
    auto_detect: bool,
    language_code: Optional[str],
    alternative_languages: Optional[List[str]],
    region: Optional[str],
) -> RecognitionConfig:
    """Create recognition config based on detection mode and region."""
    if auto_detect:
        primary, alternatives = _get_region_languages(region)
        return RecognitionConfig(
            encoding=RecognitionConfig.AudioEncoding.LINEAR16,
            sample_rate_hertz=sample_rate,
            language_code=primary,
            alternative_language_codes=alternatives,
        )
    else:
        primary_lang = language_code or "en-US"
        alt_langs = alternative_languages or ["en-US"]
        return RecognitionConfig(
            encoding=RecognitionConfig.AudioEncoding.LINEAR16,
            sample_rate_hertz=sample_rate,
            language_code=primary_lang,
            alternative_language_codes=alt_langs,
        )


def _process_recognition_results(
    response: Any, detected_language: Optional[str]
) -> tuple[str, float, int, Optional[str]]:
    """Process recognition results and extract transcript, confidence."""
    transcript = ""
    total_confidence = 0.0
    confidence_count = 0

    for result in response.results:
        transcript += result.alternatives[0].transcript + " "
        total_confidence += result.alternatives[0].confidence
        confidence_count += 1

        # Capture detected language from first result
        if detected_language is None and hasattr(result.alternatives[0], "language_code"):
            detected_language = result.alternatives[0].language_code

    return transcript, total_confidence, confidence_count, detected_language


def transcribe(
    file_path: str,
    language_code: Optional[str] = None,
    alternative_languages: Optional[List[str]] = None,
    auto_detect: bool = False,
    region: Optional[str] = None,
    client: Optional[SpeechClient] = None,
) -> Dict[str, Union[str, float]]:
    """
    Transcribe a WAV file with automatic language detection or
    specified language support.

    Args:
        file_path: Path to the WAV audio file
        language_code: Primary language code (e.g., "ur-PK", "en-US")
                      If None and auto_detect=False, defaults to "en-US"
        alternative_languages: List of alternative language codes
                              to try if primary doesn't match well
        auto_detect: If True, automatically detect the language
                    from a predefined list

    Returns:
        Dictionary containing:
        - transcript: The transcribed text
        - detected_language: The detected/used language code
        - confidence: Average confidence score

    Example:
        # Auto-detect language
        result = transcribe("audio.wav", auto_detect=True)

        # Specific language with alternatives
        result = transcribe(
            "audio.wav",
            language_code="ur-PK",
            alternative_languages=["en-US", "hi-IN"]
        )

        # Just English
        result = transcribe("audio.wav", language_code="en-US")
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Audio file not found: {file_path}")

    # Get client instance
    speech_client = _get_client(client)

    full_transcript = ""
    detected_language = None
    total_confidence = 0.0
    confidence_count = 0

    with wave.open(file_path, "rb") as wf:
        sample_rate = wf.getframerate()
        total_frames = wf.getnframes()
        frames_per_chunk = CHUNK_DURATION_SECONDS * sample_rate

        for start_frame in range(0, total_frames, frames_per_chunk):
            wf.setpos(start_frame)
            frames_to_read = min(frames_per_chunk, total_frames - start_frame)
            audio_bytes = wf.readframes(frames_to_read)

            audio = RecognitionAudio(content=audio_bytes)
            config = _create_recognition_config(
                sample_rate, auto_detect, language_code, alternative_languages, region
            )

            response = speech_client.recognize(config=config, audio=audio)

            (
                chunk_transcript,
                chunk_conf,
                chunk_count,
                detected_language,
            ) = _process_recognition_results(response, detected_language)

            full_transcript += chunk_transcript
            total_confidence += chunk_conf
            confidence_count += chunk_count

    # Calculate average confidence
    avg_confidence = total_confidence / confidence_count if confidence_count > 0 else 0.0

    # Set detected language if not found
    if detected_language is None:
        detected_language = language_code or "en-US"

    # SMART CORRECTION: Use text-based detection to override acoustic detection
    # This fixes the issue where accent causes wrong acoustic detection
    # (e.g., Pakistani accent speaking English detected as Urdu)
    text_based_language = _detect_language_from_text(full_transcript.strip())
    if text_based_language and text_based_language != detected_language:
        # Text clearly indicates a different language than acoustic detection
        # Trust the text-based detection more (e.g., Latin script = English)
        detected_language = text_based_language

    return {
        "transcript": full_transcript.strip(),
        "detected_language": detected_language,
        "language_name": get_language_name(detected_language),
        "confidence": round(avg_confidence, 2),
    }
