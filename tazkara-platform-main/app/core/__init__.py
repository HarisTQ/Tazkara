# Core configuration and infrastructure
# Core utility modules
from .auth import (
    get_google_oauth_url,
    get_user_info,
    handle_oauth_callback,
    refresh_session,
    sign_out,
    update_user_info,
    verify_token,
)
from .chat import AudioChatAssistant
from .config import get_supabase_client, settings
from .events import register_events
from .history import (
    create_history_entry,
    create_transcription,
    delete_history_entry,
    update_history_with_transcription,
)
from .logging import get_logger, setup_logging
from .security import (
    create_access_token,
    extract_token_from_header,
    generate_api_key,
    hash_password,
    verify_password,
)
from .security import verify_token as verify_jwt_token

# Note: Import transcribe function with alias to avoid shadowing the transcribe module
from .transcribe import (
    SUPPORTED_LANGUAGES,
    detect_language,
    get_all_language_codes,
    get_language_name,
)
from .transcribe import transcribe as transcribe_audio
from .transcription_orchestrator import get_available_providers, get_provider_info
from .transcription_orchestrator import transcribe as orchestrator_transcribe

__all__ = [
    # Config & Infrastructure
    "settings",
    "get_supabase_client",
    "setup_logging",
    "get_logger",
    "register_events",
    # Security
    "create_access_token",
    "verify_jwt_token",
    "hash_password",
    "verify_password",
    "generate_api_key",
    "extract_token_from_header",
    # Auth
    "get_google_oauth_url",
    "get_user_info",
    "handle_oauth_callback",
    "refresh_session",
    "sign_out",
    "update_user_info",
    "verify_token",
    # Chat
    "AudioChatAssistant",
    # History
    "create_history_entry",
    "create_transcription",
    "delete_history_entry",
    "update_history_with_transcription",
    # Transcribe
    "SUPPORTED_LANGUAGES",
    "detect_language",
    "get_all_language_codes",
    "get_language_name",
    "transcribe_audio",
    # Orchestrator
    "get_available_providers",
    "get_provider_info",
    "orchestrator_transcribe",
]
