from .auth import router as auth_router
from .chat import router as chat_router
from .health import router as health_router
from .history import router as history_router
from .recordings import router as recordings_router
from .sse import router as sse_router
from .transcription import router as transcription_router

__all__ = [
    "health_router",
    "auth_router",
    "recordings_router",
    "transcription_router",
    "chat_router",
    "history_router",
    "sse_router",
]
