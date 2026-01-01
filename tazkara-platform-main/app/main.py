import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.endpoints import (
    auth_router,
    chat_router,
    health_router,
    history_router,
    recordings_router,
    sse_router,
    transcription_router,
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Tazkara Platform API",
    description="Speech-to-text transcription and AI chat platform",
    version="1.0.0",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health_router)
app.include_router(auth_router)
app.include_router(recordings_router)
app.include_router(transcription_router)
app.include_router(chat_router)
app.include_router(history_router)
app.include_router(sse_router, prefix="/sse", tags=["SSE"])

# Log startup
logger.info("Tazkara Platform API started (MVC structure)")


if __name__ == "__app__":
    import os

    import uvicorn

    host = os.environ.get("HOST", "0.0.0.0")  # nosec B104
    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run(app, host=host, port=port)
