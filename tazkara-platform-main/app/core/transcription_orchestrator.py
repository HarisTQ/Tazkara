"""
Transcription Orchestrator - Multi-provider transcription service.

This module provides a unified interface for multiple transcription providers,
allowing flexible switching between different speech-to-text services.

Supported Providers:
- Google Cloud Speech-to-Text (default)
- OpenAI Whisper API (coming soon)
- Assembly ai
- uplift ai

"""

import logging
import os
from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, Dict, List, Optional, Union

# Import existing transcribe module (use absolute import to avoid __init__.py collision)
import app.core.transcribe as google_transcribe
from app.core.transcribe import SUPPORTED_LANGUAGES, get_language_name

# Configure logging
logger = logging.getLogger(__name__)


class TranscriptionProvider(str, Enum):
    """Supported transcription providers."""

    GOOGLE = "google"
    OPENAI_WHISPER = "openai_whisper"
    ASSEMBLYAI = "assemblyai"
    AWS_TRANSCRIBE = "aws_transcribe"
    AZURE_SPEECH = "azure_speech"
    UPLIFT_AI = "uplift_ai"


class TranscriptionResult:
    """Unified transcription result across all providers."""

    def __init__(
        self,
        transcript: str,
        detected_language: str,
        language_name: str,
        confidence: float,
        provider: str,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        self.transcript = transcript
        self.detected_language = detected_language
        self.language_name = language_name
        self.confidence = confidence
        self.provider = provider
        self.metadata = metadata or {}

    def to_dict(self) -> Dict[str, Union[str, float, Dict[str, Any]]]:
        """Convert to dictionary format."""
        return {
            "transcript": self.transcript,
            "detected_language": self.detected_language,
            "language_name": self.language_name,
            "confidence": self.confidence,
            "provider": self.provider,
            "metadata": self.metadata,
        }


class BaseTranscriptionProvider(ABC):
    """Abstract base class for transcription providers."""

    @abstractmethod
    def transcribe(
        self, file_path: str, language_code: Optional[str] = None, **kwargs
    ) -> TranscriptionResult:
        """
        Transcribe audio file.

        Args:
            file_path: Path to audio file
            language_code: Optional language code hint
            **kwargs: Provider-specific options

        Returns:
            TranscriptionResult object
        """
        pass

    @abstractmethod
    def detect_language(self, file_path: str, **kwargs) -> str:
        """
        Detect language from audio file.

        Args:
            file_path: Path to audio file
            **kwargs: Provider-specific options

        Returns:
            Detected language code
        """
        pass

    @abstractmethod
    def get_supported_languages(self) -> List[str]:
        """
        Get list of supported language codes.

        Returns:
            List of language codes
        """
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """
        Check if provider is properly configured and available.

        Returns:
            True if available, False otherwise
        """
        pass


class GoogleSpeechProvider(BaseTranscriptionProvider):
    """Google Cloud Speech-to-Text provider."""

    def __init__(self):
        self.provider_name = TranscriptionProvider.GOOGLE

    def transcribe(
        self,
        file_path: str,
        language_code: Optional[str] = None,
        alternative_languages: Optional[List[str]] = None,
        auto_detect: bool = False,
        region: Optional[str] = None,
        credentials: Optional[Dict[str, Any]] = None,
        **kwargs,
    ) -> TranscriptionResult:
        """
        Transcribe using Google Cloud Speech-to-Text.

        Args:
            credentials: Google Cloud service account credentials as a dict.
                        Currently uses hardcoded credentials; full support requires
                        refactoring transcribe.py to accept client parameter.
        """
        # TODO: Implement proper credentials support
        # Currently uses hardcoded credentials from windy-nova-471104-p8-d094fdffa8e8.json
        # To fully implement: refactor transcribe.py to accept SpeechClient instance
        if credentials:
            logger.warning(
                "Custom credentials provided but not yet fully supported. "
                "Using hardcoded credentials. Full implementation coming soon."
            )

        # Use transcribe module (uses hardcoded credentials for now)
        result = google_transcribe.transcribe(
            file_path=file_path,
            language_code=language_code,
            alternative_languages=alternative_languages,
            auto_detect=auto_detect,
            region=region,
        )

        return TranscriptionResult(
            transcript=str(result["transcript"]),
            detected_language=str(result["detected_language"]),
            language_name=str(result["language_name"]),
            confidence=float(result["confidence"]),
            provider=self.provider_name.value,
            metadata={
                "auto_detect": auto_detect,
                "region": region,
                "alternative_languages": alternative_languages,
            },
        )

    def detect_language(self, file_path: str, region: Optional[str] = None, **kwargs) -> str:
        """Detect language using Google Cloud Speech-to-Text."""
        return google_transcribe.detect_language(file_path, region)

    def get_supported_languages(self) -> List[str]:
        """Get Google Cloud Speech-to-Text supported languages."""
        return google_transcribe.get_all_language_codes()

    def is_available(self) -> bool:
        """Check if Google Cloud credentials are configured."""
        try:
            credentials_file = "windy-nova-471104-p8-d094fdffa8e8.json"
            return os.path.exists(credentials_file)
        except Exception:
            return False


class OpenAIWhisperProvider(BaseTranscriptionProvider):
    """OpenAI Whisper API provider."""

    def __init__(self):
        self.provider_name = TranscriptionProvider.OPENAI_WHISPER

    def transcribe(
        self,
        file_path: str,
        language_code: Optional[str] = None,
        credentials: Optional[Dict[str, Any]] = None,
        **kwargs,
    ) -> TranscriptionResult:
        """
        Transcribe using OpenAI Whisper API.

        Args:
            file_path: Path to audio file
            language_code: Optional language code (ISO-639-1, e.g., "en", "ur")
            credentials: Dict with "api_key" field

        Returns:
            TranscriptionResult
        """
        if not credentials or "api_key" not in credentials:
            raise ValueError("OpenAI Whisper requires credentials with 'api_key' field")

        try:
            import openai
        except ImportError:
            raise ImportError("OpenAI package not installed. Install with: pip install openai")

        # Set API key
        openai.api_key = credentials["api_key"]

        # Open audio file
        # Extract language code (e.g., "ur-PK" -> "ur", "en-US" -> "en")
        lang = language_code[:2] if language_code else None

        with open(file_path, "rb") as audio_file:
            transcription_params = {
                "model": "whisper-1",
                "file": audio_file,
                "response_format": "verbose_json",
            }
            if lang:
                transcription_params["language"] = lang

            response = openai.audio.transcriptions.create(  # type: ignore[call-overload]
                **transcription_params
            )

            # Extract detected language
            detected_lang = (
                response.language if hasattr(response, "language") else (language_code or "en")
            )

            # Hindi and Urdu are the same spoken language (Hindustani)
            # If Hindi detected, re-transcribe with Urdu to get Urdu script
            if detected_lang in ("hi", "hindi") and not lang:
                audio_file.seek(0)  # Reset file pointer
                transcription_params["language"] = "ur"
                response = openai.audio.transcriptions.create(  # type: ignore[call-overload]
                    **transcription_params
                )
                detected_lang = "ur"

        # Extract results
        transcript = response.text

        # Convert ISO-639-1 to our format (e.g., "en" -> "en-US")
        lang_map = {
            "en": "en-US",
            "ur": "ur-PK",
            "ar": "ar-SA",
            "es": "es-ES",
            "fr": "fr-FR",
            "de": "de-DE",
            "hi": "hi-IN",
            "ja": "ja-JP",
            "ko": "ko-KR",
            "zh": "zh-CN",
        }
        full_lang_code = lang_map.get(detected_lang, f"{detected_lang}-XX")

        return TranscriptionResult(
            transcript=transcript,
            detected_language=full_lang_code,
            language_name=get_language_name(full_lang_code)
            if full_lang_code in SUPPORTED_LANGUAGES
            else detected_lang,
            confidence=1.0,  # Whisper doesn't provide confidence scores
            provider=self.provider_name.value,
            metadata={"model": "whisper-1", "language_detected": detected_lang},
        )

    def detect_language(
        self, file_path: str, credentials: Optional[Dict[str, Any]] = None, **kwargs
    ) -> str:
        """Detect language using OpenAI Whisper."""
        # Whisper detects language during transcription
        result = self.transcribe(file_path, credentials=credentials, **kwargs)
        return result.detected_language

    def get_supported_languages(self) -> List[str]:
        """Get OpenAI Whisper supported languages."""
        # Whisper supports 99+ languages
        return [
            "en",
            "zh",
            "de",
            "es",
            "ru",
            "ko",
            "fr",
            "ja",
            "pt",
            "tr",
            "pl",
            "ca",
            "nl",
            "ar",
            "sv",
            "it",
            "id",
            "hi",
            "fi",
            "vi",
            "he",
            "uk",
            "el",
            "ms",
            "cs",
            "ro",
            "da",
            "hu",
            "ta",
            "no",
            "th",
            "ur",
            "hr",
            "bg",
            "lt",
            "la",
            "mi",
            "ml",
            "cy",
            "sk",
            "te",
            "fa",
            "lv",
            "bn",
            "sr",
            "az",
            "sl",
            "kn",
            "et",
            "mk",
            "br",
            "eu",
            "is",
            "hy",
            "ne",
            "mn",
            "bs",
            "kk",
            "sq",
            "sw",
            "gl",
            "mr",
            "pa",
            "si",
            "km",
            "sn",
            "yo",
            "so",
            "af",
            "oc",
            "ka",
            "be",
            "tg",
            "sd",
            "gu",
            "am",
            "yi",
            "lo",
            "uz",
            "fo",
            "ht",
            "ps",
            "tk",
            "nn",
            "mt",
            "sa",
            "lb",
            "my",
            "bo",
            "tl",
            "mg",
            "as",
            "tt",
            "haw",
            "ln",
            "ha",
            "ba",
            "jw",
            "su",
        ]

    def is_available(self) -> bool:
        """Check if OpenAI API key is configured."""
        return os.getenv("OPENAI_API_KEY") is not None


class AssemblyAIProvider(BaseTranscriptionProvider):
    """AssemblyAI transcription provider."""

    def __init__(self):
        self.provider_name = TranscriptionProvider.ASSEMBLYAI
        self.base_url = "https://api.assemblyai.com/v2"

    def transcribe(
        self,
        file_path: str,
        language_code: Optional[str] = None,
        credentials: Optional[Dict[str, Any]] = None,
        **kwargs,
    ) -> TranscriptionResult:
        """
        Transcribe using AssemblyAI.

        Args:
            file_path: Path to audio file
            language_code: Optional language code
            credentials: Dict with "api_key" field

        Returns:
            TranscriptionResult
        """
        if not credentials or "api_key" not in credentials:
            raise ValueError("AssemblyAI requires credentials with 'api_key' field")

        try:
            import requests
        except ImportError:
            raise ImportError("Requests package not installed. Install with: pip install requests")

        api_key = credentials["api_key"]
        headers = {"authorization": api_key}

        # Step 1: Upload audio file
        with open(file_path, "rb") as f:
            upload_response = requests.post(
                f"{self.base_url}/upload", headers=headers, data=f, timeout=60
            )
            upload_response.raise_for_status()
            audio_url = upload_response.json()["upload_url"]

        # Step 2: Request transcription
        transcript_request = {"audio_url": audio_url}

        # Add language detection if specified
        if language_code:
            # Convert to AssemblyAI language code format
            lang_map = {
                "en-US": "en",
                "en-GB": "en_uk",
                "es-ES": "es",
                "fr-FR": "fr",
                "de-DE": "de",
                "it-IT": "it",
                "pt-BR": "pt",
                "nl-NL": "nl",
                "hi-IN": "hi",
                "ja-JP": "ja",
                "zh-CN": "zh",
                "fi-FI": "fi",
                "ko-KR": "ko",
                "pl-PL": "pl",
                "ru-RU": "ru",
                "tr-TR": "tr",
                "uk-UA": "uk",
                "vi-VN": "vi",
            }
            assemblyai_lang = lang_map.get(language_code, "en")
            transcript_request["language_code"] = assemblyai_lang
        else:
            # Enable automatic language detection
            transcript_request["language_detection"] = True

        transcript_response = requests.post(
            f"{self.base_url}/transcript",
            headers=headers,
            json=transcript_request,
            timeout=30,
        )
        transcript_response.raise_for_status()
        transcript_id = transcript_response.json()["id"]

        # Step 3: Poll for completion
        import time

        while True:
            polling_response = requests.get(
                f"{self.base_url}/transcript/{transcript_id}", headers=headers, timeout=30
            )
            polling_response.raise_for_status()
            result = polling_response.json()

            if result["status"] == "completed":
                break
            elif result["status"] == "error":
                raise Exception(f"AssemblyAI transcription failed: {result.get('error')}")

            time.sleep(1)  # Poll every second

        # Extract results
        transcript = result["text"]
        detected_lang = result.get("language_code", language_code or "en")
        confidence = result.get("confidence", 0.0)

        # Convert AssemblyAI language code back to our format
        reverse_lang_map = {
            "en": "en-US",
            "en_uk": "en-GB",
            "es": "es-ES",
            "fr": "fr-FR",
            "de": "de-DE",
            "it": "it-IT",
            "pt": "pt-BR",
            "nl": "nl-NL",
            "hi": "hi-IN",
            "ja": "ja-JP",
            "zh": "zh-CN",
            "fi": "fi-FI",
            "ko": "ko-KR",
            "pl": "pl-PL",
            "ru": "ru-RU",
            "tr": "tr-TR",
            "uk": "uk-UA",
            "vi": "vi-VN",
        }
        full_lang_code = reverse_lang_map.get(detected_lang, "en-US")

        return TranscriptionResult(
            transcript=transcript,
            detected_language=full_lang_code,
            language_name=get_language_name(full_lang_code),
            confidence=confidence,
            provider=self.provider_name.value,
            metadata={
                "transcript_id": transcript_id,
                "words_count": len(result.get("words", [])),
                "audio_duration": result.get("audio_duration"),
            },
        )

    def detect_language(
        self, file_path: str, credentials: Optional[Dict[str, Any]] = None, **kwargs
    ) -> str:
        """Detect language using AssemblyAI."""
        result = self.transcribe(file_path, credentials=credentials, **kwargs)
        return result.detected_language

    def get_supported_languages(self) -> List[str]:
        """Get AssemblyAI supported languages."""
        return [
            "en-US",
            "en-GB",
            "es-ES",
            "fr-FR",
            "de-DE",
            "it-IT",
            "pt-BR",
            "nl-NL",
            "hi-IN",
            "ja-JP",
            "zh-CN",
            "fi-FI",
            "ko-KR",
            "pl-PL",
            "ru-RU",
            "tr-TR",
            "uk-UA",
            "vi-VN",
        ]

    def is_available(self) -> bool:
        """Check if AssemblyAI API key is configured."""
        return os.getenv("ASSEMBLYAI_API_KEY") is not None


class AWSTranscribeProvider(BaseTranscriptionProvider):
    """AWS Transcribe provider (placeholder for future implementation)."""

    def __init__(self):
        self.provider_name = TranscriptionProvider.AWS_TRANSCRIBE

    def transcribe(
        self, file_path: str, language_code: Optional[str] = None, **kwargs
    ) -> TranscriptionResult:
        """Transcribe using AWS Transcribe."""
        raise NotImplementedError(
            "AWS Transcribe provider is not yet implemented. "
            "To implement: pip install boto3 and configure AWS credentials."
        )

    def detect_language(self, file_path: str, **kwargs) -> str:
        """Detect language using AWS Transcribe."""
        raise NotImplementedError("AWS Transcribe provider is not yet implemented.")

    def get_supported_languages(self) -> List[str]:
        """Get AWS Transcribe supported languages."""
        return [
            "en-US",
            "es-US",
            "en-GB",
            "fr-CA",
            "fr-FR",
            "en-AU",
            "it-IT",
            "de-DE",
            "pt-BR",
            "ja-JP",
            "ko-KR",
            "zh-CN",
            "hi-IN",
            "ar-SA",
            "ru-RU",
            "pt-PT",
            "nl-NL",
            "id-ID",
            "ta-IN",
            "te-IN",
            "tr-TR",
            "th-TH",
        ]

    def is_available(self) -> bool:
        """Check if AWS credentials are configured."""
        return (
            os.getenv("AWS_ACCESS_KEY_ID") is not None
            and os.getenv("AWS_SECRET_ACCESS_KEY") is not None
        )


class AzureSpeechProvider(BaseTranscriptionProvider):
    """Azure Speech Services provider (placeholder for future implementation)."""

    def __init__(self):
        self.provider_name = TranscriptionProvider.AZURE_SPEECH

    def transcribe(
        self, file_path: str, language_code: Optional[str] = None, **kwargs
    ) -> TranscriptionResult:
        """Transcribe using Azure Speech Services."""
        raise NotImplementedError(
            "Azure Speech provider is not yet implemented. "
            "To implement: pip install azure-cognitiveservices-speech "
            "and configure Azure credentials."
        )

    def detect_language(self, file_path: str, **kwargs) -> str:
        """Detect language using Azure Speech Services."""
        raise NotImplementedError("Azure Speech provider is not yet implemented.")

    def get_supported_languages(self) -> List[str]:
        """Get Azure Speech Services supported languages."""
        return [
            "ar-EG",
            "ar-SA",
            "bg-BG",
            "ca-ES",
            "cs-CZ",
            "da-DK",
            "de-DE",
            "el-GR",
            "en-US",
            "en-GB",
            "es-ES",
            "es-MX",
            "fi-FI",
            "fr-FR",
            "fr-CA",
            "he-IL",
            "hi-IN",
            "hr-HR",
            "hu-HU",
            "id-ID",
            "it-IT",
            "ja-JP",
            "ko-KR",
            "ms-MY",
            "nb-NO",
            "nl-NL",
            "pl-PL",
            "pt-BR",
            "pt-PT",
            "ro-RO",
            "ru-RU",
            "sk-SK",
            "sl-SI",
            "sv-SE",
            "ta-IN",
            "te-IN",
            "th-TH",
            "tr-TR",
            "uk-UA",
            "vi-VN",
            "zh-CN",
            "zh-HK",
        ]

    def is_available(self) -> bool:
        """Check if Azure credentials are configured."""
        return (
            os.getenv("AZURE_SPEECH_KEY") is not None
            and os.getenv("AZURE_SPEECH_REGION") is not None
        )


class UpliftAiProvider(BaseTranscriptionProvider):
    """Uplift AI Speech-to-Text provider using REST API."""

    def __init__(self):
        self.provider_name = TranscriptionProvider.UPLIFT_AI
        self.base_url = "https://api.upliftai.org/v1"

    def transcribe(
        self,
        file_path: str,
        language_code: Optional[str] = None,
        credentials: Optional[Dict[str, Any]] = None,
        **kwargs,
    ) -> TranscriptionResult:
        """
        Transcribe using Uplift AI Speech-to-Text REST API.

        Args:
            file_path: Path to audio file
            language_code: Optional language code (e.g., "ur")
            credentials: Dict with "api_key" field

        Returns:
            TranscriptionResult
        """
        import requests

        if not credentials or "api_key" not in credentials:
            raise ValueError("Uplift AI requires credentials with 'api_key' field")

        api_key = credentials["api_key"]
        model = credentials.get("model", "scribe")
        domain = credentials.get("domain")

        # Prepare request
        url = f"{self.base_url}/transcribe/speech-to-text"
        headers = {"Authorization": f"Bearer {api_key}"}

        # Prepare form data
        data = {"model": model}

        # Set language (default to "ur" for Urdu)
        if language_code:
            # Convert language codes like "ur-PK" to "ur"
            data["language"] = language_code.split("-")[0]
        else:
            data["language"] = "ur"

        if domain:
            data["domain"] = domain

        # Send request with file
        try:
            with open(file_path, "rb") as audio_file:
                files = {"file": audio_file}
                response = requests.post(url, headers=headers, data=data, files=files, timeout=300)

            # Handle response
            if response.status_code == 200:
                result_data = response.json()
                transcript = result_data.get("text", "")

                detected_lang = language_code or "ur-PK"

                return TranscriptionResult(
                    transcript=transcript,
                    detected_language=detected_lang,
                    language_name=get_language_name(detected_lang)
                    if detected_lang in SUPPORTED_LANGUAGES
                    else detected_lang.split("-")[0],
                    confidence=1.0,
                    provider=self.provider_name.value,
                    metadata={"model": model, "service": "uplift_ai"},
                )
            elif response.status_code == 400:
                raise ValueError(f"Invalid parameters or file format: {response.text}")
            elif response.status_code == 402:
                raise ValueError(f"Insufficient credits or billing issue: {response.text}")
            elif response.status_code == 413:
                raise ValueError("File exceeds 25MB limit")
            elif response.status_code == 429:
                raise ValueError("Rate limit exceeded, please try again later")
            else:
                raise ValueError(f"Uplift AI API error {response.status_code}: {response.text}")

        except requests.exceptions.RequestException as e:
            raise ValueError(f"Request failed: {str(e)}")

    def detect_language(
        self, file_path: str, credentials: Optional[Dict[str, Any]] = None, **kwargs
    ) -> str:
        """Detect language using Uplift AI Speech Services."""
        result = self.transcribe(file_path, credentials=credentials, **kwargs)
        return result.detected_language

    def get_supported_languages(self) -> List[str]:
        """Get Uplift AI supported languages."""
        return ["ur"]

    def is_available(self) -> bool:
        """Check if Uplift AI credentials are configured."""
        return os.getenv("UPLIFTAI_KEY") is not None


class TranscriptionOrchestrator:
    """
    Orchestrator for managing multiple transcription providers.

    This class provides a unified interface to work with different
    transcription services and automatically falls back to available
    providers if the requested one is unavailable.
    """

    def __init__(self, default_provider: TranscriptionProvider = TranscriptionProvider.GOOGLE):
        """
        Initialize the orchestrator.

        Args:
            default_provider: The default provider to use
        """
        self.default_provider = default_provider
        self.providers: Dict[TranscriptionProvider, BaseTranscriptionProvider] = {
            TranscriptionProvider.GOOGLE: GoogleSpeechProvider(),
            TranscriptionProvider.OPENAI_WHISPER: OpenAIWhisperProvider(),
            TranscriptionProvider.ASSEMBLYAI: AssemblyAIProvider(),
            TranscriptionProvider.AWS_TRANSCRIBE: AWSTranscribeProvider(),
            TranscriptionProvider.AZURE_SPEECH: AzureSpeechProvider(),
            TranscriptionProvider.UPLIFT_AI: UpliftAiProvider(),
        }

    def get_provider(
        self,
        provider: Optional[TranscriptionProvider] = None,
        skip_availability_check: bool = False,
    ) -> BaseTranscriptionProvider:
        """
        Get a transcription provider instance.

        Args:
            provider: The provider to get, or None for default
            skip_availability_check: Skip availability check
            (used when credentials provided in request)

        Returns:
            Provider instance

        Raises:
            ValueError: If provider is not supported or not available
        """
        provider = provider or self.default_provider

        if provider not in self.providers:
            raise ValueError(f"Provider {provider} is not supported")

        provider_instance = self.providers[provider]

        # Skip availability check if credentials are provided in request
        if not skip_availability_check and not provider_instance.is_available():
            raise ValueError(
                f"Provider {provider} is not available. "
                f"Please configure the required credentials."
            )

        return provider_instance

    def transcribe(
        self,
        file_path: str,
        provider: Optional[TranscriptionProvider] = None,
        language_code: Optional[str] = None,
        auto_fallback: bool = True,
        **kwargs,
    ) -> TranscriptionResult:
        """
        Transcribe audio file using specified or default provider.

        Args:
            file_path: Path to audio file
            provider: Provider to use (None for default)
            language_code: Optional language code hint
            auto_fallback: If True, try other providers if primary fails
            **kwargs: Provider-specific options

        Returns:
            TranscriptionResult object

        Raises:
            ValueError: If no providers are available
        """
        provider = provider or self.default_provider

        # Skip availability check if credentials are provided
        has_credentials = "credentials" in kwargs and kwargs["credentials"] is not None

        try:
            provider_instance = self.get_provider(provider, skip_availability_check=has_credentials)
            return provider_instance.transcribe(
                file_path=file_path, language_code=language_code, **kwargs
            )
        except Exception as e:
            if not auto_fallback:
                raise

            # Try fallback to other available providers
            print(f"Provider {provider} failed: {e}. Trying fallback...")
            for fallback_provider in self.providers:
                if fallback_provider == provider:
                    continue

                try:
                    provider_instance = self.get_provider(fallback_provider)
                    print(f"Using fallback provider: {fallback_provider}")
                    return provider_instance.transcribe(
                        file_path=file_path, language_code=language_code, **kwargs
                    )
                except Exception as fallback_error:
                    logger.warning(
                        f"Fallback provider {fallback_provider} failed: {fallback_error}"
                    )
                    continue

            raise ValueError(f"All transcription providers failed. Original error: {e}")

    def detect_language(
        self, file_path: str, provider: Optional[TranscriptionProvider] = None, **kwargs
    ) -> str:
        """
        Detect language from audio file.

        Args:
            file_path: Path to audio file
            provider: Provider to use (None for default)
            **kwargs: Provider-specific options

        Returns:
            Detected language code
        """
        provider_instance = self.get_provider(provider)
        return provider_instance.detect_language(file_path, **kwargs)

    def get_available_providers(self) -> List[str]:
        """
        Get list of available (configured) providers.

        Returns:
            List of available provider names
        """
        available = []
        for provider_name, provider_instance in self.providers.items():
            if provider_instance.is_available():
                available.append(provider_name.value)
        return available

    def get_all_providers(self) -> List[str]:
        """
        Get list of all supported providers.

        Returns:
            List of all provider names
        """
        return [provider.value for provider in self.providers.keys()]

    def get_provider_info(self, provider: Optional[TranscriptionProvider] = None) -> Dict[str, Any]:
        """
        Get information about a provider.

        Args:
            provider: Provider to get info for (None for all)

        Returns:
            Dictionary with provider information
        """
        if provider:
            provider_instance = self.providers[provider]
            return {
                "name": provider.value,
                "available": provider_instance.is_available(),
                "supported_languages_count": len(provider_instance.get_supported_languages()),
            }

        # Return info for all providers
        return {
            name.value: {
                "available": instance.is_available(),
                "supported_languages_count": len(instance.get_supported_languages()),
            }
            for name, instance in self.providers.items()
        }


# Global orchestrator instance
orchestrator = TranscriptionOrchestrator()


# Convenience functions for backward compatibility
def transcribe(
    file_path: str, provider: Optional[str] = None, language_code: Optional[str] = None, **kwargs
) -> Dict[str, Union[str, float, Dict[str, Any]]]:
    """
    Transcribe audio file using the orchestrator.

    Args:
        file_path: Path to audio file
        provider: Provider name (e.g., "google", "openai_whisper")
        language_code: Optional language code hint
        **kwargs: Provider-specific options

    Returns:
        Dictionary with transcription results
    """
    provider_enum = TranscriptionProvider(provider) if provider else None
    result = orchestrator.transcribe(
        file_path=file_path, provider=provider_enum, language_code=language_code, **kwargs
    )
    return result.to_dict()


def get_available_providers() -> List[str]:
    """Get list of available transcription providers."""
    return orchestrator.get_available_providers()


def get_provider_info(provider: Optional[str] = None) -> Dict[str, Any]:
    """Get information about transcription providers."""
    provider_enum = TranscriptionProvider(provider) if provider else None
    return orchestrator.get_provider_info(provider_enum)
