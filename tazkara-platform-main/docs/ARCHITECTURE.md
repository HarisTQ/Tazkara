# Tazkara Platform - Architecture Documentation

## Table of Contents
- [How This Architecture Was Created](#how-this-architecture-was-created)
- [Architecture Overview](#architecture-overview)
- [Directory Structure](#directory-structure)
- [Layer Descriptions](#layer-descriptions)
- [Data Flow](#data-flow)
- [Database Schema](#database-schema)
- [API Endpoints](#api-endpoints)
- [Key Components](#key-components)

---

## How This Architecture Was Created

### Design Philosophy

The Tazkara Platform follows a **layered architecture** pattern, inspired by:

1. **Clean Architecture** (Robert C. Martin) - Separation of concerns with clear boundaries
2. **Repository Pattern** - Abstracting data access from business logic
3. **Service Layer Pattern** - Encapsulating business logic in dedicated services
4. **MVC-like Structure** - Adapted for API development (Models, Views→Endpoints, Controllers→Services)

### Why This Structure?

| Decision | Reason |
|----------|--------|
| **FastAPI Framework** | Async support, automatic OpenAPI docs, type hints, high performance |
| **Layered Architecture** | Testability, maintainability, separation of concerns |
| **Repository Pattern** | Swap databases easily, mock data access in tests |
| **Service Layer** | Reusable business logic, thin controllers |
| **Supabase Backend** | PostgreSQL + Auth + Storage in one platform, real-time capabilities |

### Architecture Evolution

```
Initial Monolith → MVC Refactor → Layered Architecture
     ↓                 ↓                    ↓
  app.py         endpoints/           api/
                 services/            services/
                                      repositories/
                                      schemas/
```

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                         CLIENT LAYER                                 │
│              (Web App, Mobile App, CLI, External APIs)               │
└─────────────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
┌─────────────────────────────────────────────────────────────────────┐
│                          API LAYER                                   │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐   │
│  │   /health   │ │   /auth     │ │ /recordings │ │   /chat     │   │
│  └─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘   │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐                    │
│  │/transcription│ │  /history  │ │  /sessions  │  FastAPI Routers   │
│  └─────────────┘ └─────────────┘ └─────────────┘                    │
└─────────────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        SERVICE LAYER                                 │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐   │
│  │AuthService  │ │StorageService│ │ChunkService │ │RedisService │   │
│  └─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘   │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐                    │
│  │TranscriptionService│ │ChatService│ │HistoryService│  Business Logic │
│  └─────────────┘ └─────────────┘ └─────────────┘                    │
└─────────────────────────────────────────────────────────────────────┘
                                   │
                        ┌──────────┴──────────┐
                        ▼                     ▼
┌───────────────────────────────┐  ┌──────────────────────────────────┐
│        REPOSITORY LAYER       │  │         WORKER LAYER             │
│  ┌─────────────┐ ┌──────────┐ │  │  ┌─────────────┐ ┌────────────┐ │
│  │BaseRepository│ │ChunkRepo │ │  │  │RedisWorker  │ │Transcription│ │
│  └─────────────┘ └──────────┘ │  │  │             │ │   Task     │ │
│  ┌─────────────┐ ┌──────────┐ │  │  └─────────────┘ └────────────┘ │
│  │RecordingRepo│ │UserRepo  │ │  │       Background Job Processing  │
│  └─────────────┘ └──────────┘ │  └──────────────────────────────────┘
└───────────────────────────────┘             │
                │                             │
                ▼                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│                       DATA LAYER                                     │
│  ┌──────────────────────┐  ┌──────────────────┐  ┌───────────────┐ │
│  │   Supabase Database  │  │ Supabase Storage │  │     Redis     │ │
│  │   (PostgreSQL)       │  │ (S3-compatible)  │  │  (Job Queue)  │ │
│  │   - profiles         │  │ - recordings/    │  │               │ │
│  │   - recordings       │  │ - sessions/      │  │ - transcription│
│  │   - recording_chunks │  │   *.wav, *.m4a   │  │   _jobs       │ │
│  │   - transcriptions   │  │                  │  │ - dead_letter │ │
│  │   - history          │  │                  │  │   _queue      │ │
│  └──────────────────────┘  └──────────────────┘  └───────────────┘ │
└─────────────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    EXTERNAL SERVICES (Providers)                     │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐   │
│  │   OpenAI    │ │   Google    │ │   Uplift    │ │   Gemini    │   │
│  │   Whisper   │ │Speech-to-Text│ │     AI     │ │             │   │
│  └─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Directory Structure

```
tazkara-platform/
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastAPI app entry point
│   │
│   ├── api/                       # API Layer
│   │   ├── __init__.py
│   │   ├── deps.py                # Dependency injection
│   │   ├── middleware.py          # CORS, logging middleware
│   │   └── v1/
│   │       ├── __init__.py
│   │       └── endpoints/         # Route handlers
│   │           ├── __init__.py
│   │           ├── auth.py        # Authentication routes
│   │           ├── chat.py        # AI chat routes
│   │           ├── health.py      # Health check routes
│   │           ├── history.py     # History routes
│   │           ├── recordings.py  # Recording upload/management
│   │           └── transcription.py # Transcription routes
│   │
│   ├── services/                  # Service Layer (Business Logic)
│   │   ├── __init__.py
│   │   ├── auth_service.py        # Authentication logic
│   │   ├── chat_service.py        # AI chat logic
│   │   ├── chunk_service.py       # Chunked upload logic
│   │   ├── history_service.py     # History management
│   │   ├── redis_service.py       # Redis queue operations
│   │   ├── storage_service.py     # File upload/download
│   │   └── transcription_service.py # Transcription orchestration
│   │
│   ├── repositories/              # Repository Layer (Data Access)
│   │   ├── __init__.py
│   │   ├── base.py                # Base CRUD operations
│   │   ├── user_repository.py     # User data access
│   │   ├── recording_repository.py # Recording data access
│   │   ├── transcript_repository.py # Transcript data access
│   │   └── history_repository.py  # History data access
│   │
│   ├── core/                      # Core Business Logic
│   │   ├── __init__.py
│   │   ├── config.py              # Settings & environment
│   │   ├── auth.py                # Auth utilities
│   │   ├── transcribe.py          # Transcription logic
│   │   ├── transcription_orchestrator.py # Multi-provider orchestrator
│   │   ├── chat.py                # Chat logic
│   │   ├── history.py             # History logic
│   │   ├── dictate.py             # Voice dictation
│   │   └── mic.py                 # Microphone handling
│   │
│   ├── schemas/                   # Pydantic Models (Request/Response)
│   │   ├── __init__.py
│   │   ├── user.py                # User schemas
│   │   ├── recording.py           # Recording schemas
│   │   ├── transcript.py          # Transcript schemas
│   │   ├── chat.py                # Chat schemas
│   │   ├── history.py             # History schemas
│   │   ├── token.py               # Auth token schemas
│   │   ├── health.py              # Health check schemas
│   │   ├── chunk.py               # Streaming chunk schemas
│   │   └── common.py              # Shared schemas
│   │
│   ├── models/                    # Database Models
│   │   ├── __init__.py
│   │   └── schemas.py             # SQLAlchemy/Pydantic models
│   │
│   ├── db/                        # Database Configuration
│   │   ├── __init__.py
│   │   ├── base.py                # Base model class
│   │   ├── session.py             # Database session
│   │   └── init_db.py             # DB initialization
│   │
│   ├── exceptions/                # Custom Exceptions
│   │   ├── __init__.py
│   │   ├── base.py                # Base exception classes
│   │   ├── auth.py                # Auth exceptions
│   │   ├── recording.py           # Recording exceptions
│   │   └── storage.py             # Storage exceptions
│   │
│   ├── utils/                     # Utility Functions
│   │   ├── __init__.py
│   │   └── helpers.py             # Helper functions
│   │
│   └── workers/                   # Background Workers (Redis-based)
│       ├── __init__.py
│       ├── redis_worker.py        # Worker loop for job processing
│       ├── tasks/
│       │   ├── __init__.py
│       │   └── transcription.py   # Transcription job handler
│       └── utils/
│           ├── __init__.py
│           └── retry.py           # Exponential backoff retry
│
├── tests/                         # Test Suite
│   ├── __init__.py
│   ├── conftest.py                # Pytest fixtures
│   ├── test_repositories.py       # Repository tests
│   ├── test_services.py           # Service tests
│   ├── test_*_routes.py           # Endpoint tests
│   └── ...
│
├── migrations/                    # Database migrations
├── scripts/                       # Utility scripts
├── deploy/                        # Deployment configs
│
├── .env                           # Environment variables
├── requirements.txt               # Python dependencies
├── pyproject.toml                 # Project configuration
├── Dockerfile                     # Container definition
└── docker-compose.yml             # Multi-container setup
```

---

## Layer Descriptions

### 1. API Layer (`app/api/`)

**Purpose:** Handle HTTP requests/responses, input validation, route definition

```python
# Example: app/api/v1/endpoints/recordings.py
@router.post("/recordings")
async def upload_recording(
    file: UploadFile = File(...),
    authorization: Optional[str] = Header(None),
) -> Any:
    # Delegates to service layer
    result = storage_service.upload_file(content, filename, content_type, user_id)
    return result
```

**Responsibilities:**
- Define routes and HTTP methods
- Parse request parameters
- Validate input (via Pydantic)
- Return HTTP responses
- Handle HTTP exceptions

### 2. Service Layer (`app/services/`)

**Purpose:** Business logic, orchestration, external API calls

```python
# Example: app/services/storage_service.py
class StorageService:
    def upload_file(self, file_content, filename, content_type, user_id):
        # 1. Upload to Supabase Storage
        # 2. Save metadata to database
        # 3. Return result
```

**Responsibilities:**
- Implement business rules
- Coordinate between repositories
- Call external APIs (OpenAI, Google Cloud)
- Transaction management

### 3. Repository Layer (`app/repositories/`)

**Purpose:** Data access abstraction, CRUD operations

```python
# Example: app/repositories/base.py
class BaseRepository:
    def get_by_id(self, id: str) -> Optional[Dict[str, Any]]:
        result = self._table().select("*").eq("id", id).single().execute()
        return cast(Optional[Dict[str, Any]], result.data)

    def create(self, data: Dict[str, Any]) -> Dict[str, Any]:
        result = self._table().insert(data).execute()
        return cast(Dict[str, Any], result.data[0] if result.data else {})
```

**Responsibilities:**
- Abstract database operations
- Provide type-safe data access
- Enable easy mocking in tests
- Centralize query logic

### 4. Schema Layer (`app/schemas/`)

**Purpose:** Request/response validation, data serialization

```python
# Example: app/schemas/recording.py
class RecordingResponse(BaseModel):
    id: str
    filename: str
    file_url: str
    file_size: int
    content_type: str
```

### 5. Core Layer (`app/core/`)

**Purpose:** Core business logic, configuration, utilities

**Key Components:**
- `config.py` - Environment variables, settings
- `transcription_orchestrator.py` - Multi-provider transcription
- `auth.py` - Authentication utilities

---

## Data Flow

### Recording Upload Flow

```
Client                API                 Service              Repository           Database
  │                    │                     │                     │                    │
  │  POST /recordings  │                     │                     │                    │
  │  (audio file)      │                     │                     │                    │
  │───────────────────>│                     │                     │                    │
  │                    │                     │                     │                    │
  │                    │  upload_file()      │                     │                    │
  │                    │────────────────────>│                     │                    │
  │                    │                     │                     │                    │
  │                    │                     │  Upload to Storage  │                    │
  │                    │                     │─────────────────────────────────────────>│
  │                    │                     │                     │                    │
  │                    │                     │  Insert metadata    │                    │
  │                    │                     │────────────────────>│                    │
  │                    │                     │                     │     INSERT         │
  │                    │                     │                     │───────────────────>│
  │                    │                     │                     │                    │
  │                    │                     │                     │    { record }      │
  │                    │                     │                     │<───────────────────│
  │                    │                     │                     │                    │
  │                    │                     │    { result }       │                    │
  │                    │                     │<────────────────────│                    │
  │                    │                     │                     │                    │
  │                    │    { response }     │                     │                    │
  │                    │<────────────────────│                     │                    │
  │                    │                     │                     │                    │
  │    { JSON }        │                     │                     │                    │
  │<───────────────────│                     │                     │                    │
```

### Transcription Flow

```
Client → POST /transcription/start
       → TranscriptionService.start_transcription()
       → TranscriptionOrchestrator.transcribe()
       → [Google Cloud | OpenAI Whisper | AssemblyAI] (with fallback)
       → TranscriptRepository.create()
       → Return { transcript_id, text, ... }
```

### Chunked Upload Flow (Long Recordings)

For recordings longer than 30 seconds, audio is split into chunks:

```
┌──────────────────────────────────────────────────────────────────────────┐
│                        CHUNK UPLOAD FLOW                                  │
└──────────────────────────────────────────────────────────────────────────┘

Frontend                 API                  Redis              Supabase
   │                      │                    │                    │
   │  1. POST /sessions/start                  │                    │
   │─────────────────────>│                    │                    │
   │                      │────────────────────────────────────────>│
   │  { session_id }      │                    │                    │
   │<─────────────────────│                    │                    │
   │                      │                    │                    │
   │  2. POST /sessions/{id}/chunks            │                    │
   │     (chunk_number=1, provider=openai)     │                    │
   │─────────────────────>│                    │                    │
   │                      │  Save chunk file   │                    │
   │                      │────────────────────────────────────────>│
   │                      │                    │                    │
   │                      │  Queue job         │                    │
   │                      │───────────────────>│                    │
   │  { chunk_id, job_id }│                    │                    │
   │<─────────────────────│                    │                    │
   │                      │                    │                    │
   │  ... repeat for chunks 2, 3, 4 ...        │                    │
   │                      │                    │                    │
   │  3. POST /sessions/{id}/complete          │                    │
   │─────────────────────>│                    │                    │
   │                      │  Merge chunks (ffmpeg)                  │
   │                      │────────────────────────────────────────>│
   │  { file_url }        │                    │                    │
   │<─────────────────────│                    │                    │
```

### Redis Job Queue Flow

```
┌──────────────────────────────────────────────────────────────────────────┐
│                     BACKGROUND TRANSCRIPTION FLOW                         │
└──────────────────────────────────────────────────────────────────────────┘

Redis Queue              Worker                Provider           Supabase
     │                     │                      │                  │
     │  transcription_jobs │                      │                  │
     │  ┌───────────────┐  │                      │                  │
     │  │ {             │  │                      │                  │
     │  │   job_id,     │  │                      │                  │
     │  │   chunk_id,   │  │                      │                  │
     │  │   file_url,   │  │                      │                  │
     │  │   provider    │  │                      │                  │
     │  │ }             │  │                      │                  │
     │  └───────────────┘  │                      │                  │
     │         │           │                      │                  │
     │         │  1. BLPOP │                      │                  │
     │         │<─────────>│                      │                  │
     │                     │                      │                  │
     │                     │  2. Download audio   │                  │
     │                     │─────────────────────────────────────────>│
     │                     │<─────────────────────────────────────────│
     │                     │                      │                  │
     │                     │  3. Transcribe       │                  │
     │                     │─────────────────────>│                  │
     │                     │     (openai/google/  │                  │
     │                     │      uplift/gemini)  │                  │
     │                     │<─────────────────────│                  │
     │                     │                      │                  │
     │                     │  4. Save transcript  │                  │
     │                     │─────────────────────────────────────────>│
     │                     │                      │                  │
     │                     │  5. Update status    │                  │
     │                     │─────────────────────────────────────────>│
```

### Provider Selection

Transcription jobs support multiple AI providers:

| Provider | API Key Variable | Description |
|----------|------------------|-------------|
| `openai` | `OPENAI_API_KEY` | OpenAI Whisper (default) |
| `google` | `GOOGLE_API_KEY` | Google Cloud Speech-to-Text |
| `uplift` | `UPLIFTAI_KEY` | Uplift AI Transcription |
| `gemini` | `GOOGLE_API_KEY` | Google Gemini AI |

Provider is specified per-chunk at upload time:
```bash
POST /recordings/sessions/{id}/chunks
  - file: chunk.m4a
  - chunk_number: 1
  - provider: "google"  # or "openai", "uplift", "gemini"
```

---

## Database Schema

### `recordings` Table

| Column | Type | Description |
|--------|------|-------------|
| `id` | UUID | Primary key |
| `session_id` | UUID | Session ID for chunked uploads |
| `filename` | TEXT | Original filename |
| `content` | BYTEA | (Optional) raw audio data |
| `created_at` | TIMESTAMPTZ | Upload timestamp |
| `completed_at` | TIMESTAMPTZ | Session completion time |
| `storage_path` | TEXT | Path in Supabase Storage |
| `file_url` | TEXT | Public URL (merged file) |
| `file_size` | INT8 | Size in bytes |
| `content_type` | TEXT | MIME type (audio/wav, audio/mp4) |
| `detected_language` | TEXT | Auto-detected language |
| `user_id` | UUID | Foreign key to profiles |
| `status` | TEXT | active, completed, failed |
| `total_chunks` | INT | Number of chunks |
| `total_duration_ms` | INT | Total duration in ms |

### `recording_chunks` Table

| Column | Type | Description |
|--------|------|-------------|
| `id` | UUID | Primary key |
| `recording_id` | UUID | Foreign key to recordings |
| `chunk_number` | INT | Sequence number (1, 2, 3...) |
| `storage_path` | TEXT | Path in Supabase Storage |
| `file_url` | TEXT | Public URL |
| `file_size` | INT8 | Size in bytes |
| `content_type` | TEXT | MIME type |
| `duration_ms` | INT | Chunk duration |
| `status` | TEXT | uploaded, queued, processing, transcribed, failed |
| `transcript` | TEXT | Transcribed text |
| `transcription_job_id` | UUID | Redis job ID |
| `created_at` | TIMESTAMPTZ | Upload timestamp |

### `transcriptions` Table

| Column | Type | Description |
|--------|------|-------------|
| `id` | UUID | Primary key |
| `recording_id` | UUID | Foreign key to recordings |
| `user_id` | UUID | Foreign key to profiles |
| `transcript` | TEXT | Transcribed text |
| `language` | TEXT | Detected/specified language |
| `provider` | TEXT | Transcription provider used |
| `created_at` | TIMESTAMPTZ | Timestamp |

### `profiles` Table

| Column | Type | Description |
|--------|------|-------------|
| `id` | UUID | Primary key |
| `user_id` | UUID | Supabase Auth user ID |
| `email` | TEXT | User email |
| `name` | TEXT | Display name |
| `avatar_url` | TEXT | Profile picture URL |
| `created_at` | TIMESTAMPTZ | Account creation |

### `history` Table

| Column | Type | Description |
|--------|------|-------------|
| `id` | UUID | Primary key |
| `user_id` | UUID | Foreign key to profiles |
| `recording_id` | UUID | Foreign key to recordings |
| `action` | TEXT | Action type |
| `created_at` | TIMESTAMPTZ | Timestamp |

---

## API Endpoints

### Core Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Root endpoint |
| GET | `/api/health` | Health check |
| POST | `/recordings` | Upload recording (direct) |
| GET | `/recordings` | List recordings |
| GET | `/recordings/{id}` | Get recording |
| DELETE | `/recordings/{id}` | Delete recording |
| GET | `/recordings/chunk-config` | Get chunk configuration |

### Chunked Upload Endpoints (Sessions)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/recordings/sessions/start` | Create new recording session |
| POST | `/recordings/sessions/{id}/chunks` | Upload audio chunk |
| POST | `/recordings/sessions/{id}/complete` | Finalize session & merge chunks |
| GET | `/recordings/sessions/{id}/status` | Get session progress |
| GET | `/recordings/sessions/{id}/chunks` | List all chunks |
| DELETE | `/recordings/sessions/{id}` | Delete session |

### Transcription Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/transcription/start` | Start transcription |
| GET | `/transcription/stream/{id}` | Stream transcription (SSE) |
| POST | `/transcription/orchestrator/recording/{id}` | Orchestrated transcription |

### Other Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/chat` | AI chat |
| GET | `/history` | Get user history |
| POST | `/auth/login` | Login |
| POST | `/auth/register` | Register |
| GET | `/auth/me` | Current user |

---

## Key Components

### TranscriptionOrchestrator

Multi-provider transcription with automatic fallback:

```
┌─────────────────────────────────────────┐
│       TranscriptionOrchestrator         │
│                                         │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐ │
│  │ Google  │  │ OpenAI  │  │Assembly │ │
│  │ Cloud   │──│ Whisper │──│   AI    │ │
│  │ (Primary)│  │(Fallback)│ │(Fallback)│ │
│  └─────────┘  └─────────┘  └─────────┘ │
│                                         │
│  Features:                              │
│  - Auto language detection              │
│  - Provider selection                   │
│  - Automatic fallback on failure        │
│  - Streaming support                    │
└─────────────────────────────────────────┘
```

### StorageService

Handles file uploads to Supabase Storage:

```python
# Supported formats: WAV, M4A, MP3, WebM, OGG
# Flow: Upload to bucket → Save metadata → Return URL
```

### RedisService

Centralized Redis operations for job queuing:

```python
# Queue Names
TRANSCRIPTION_QUEUE = "transcription_jobs"
DEAD_LETTER_QUEUE = "dead_letter_queue"

# Key Operations
redis_service.enqueue_transcription(job_id, chunk_id, file_url, provider)
redis_service.get_transcription_job(timeout=5)
redis_service.get_transcription_queue_stats()
redis_service.health_check()
```

### ChunkService

Manages chunked audio uploads for long recordings:

```python
# Session Management
chunk_service.create_session(user_id, session_id)
chunk_service.complete_session(session_id)
chunk_service.get_session_status(session_id)

# Chunk Operations
chunk_service.upload_chunk(session_id, chunk_number, file, provider)
chunk_service.get_chunks(session_id)
```

### Background Worker

Processes transcription jobs from Redis queue:

```bash
# Start worker (separate terminal)
python scripts/start_worker.py

# Worker Flow:
# 1. Poll Redis queue for jobs
# 2. Download audio from Supabase
# 3. Send to transcription provider
# 4. Save transcript to database
# 5. Update chunk status
```

### Authentication Flow

```
Google OAuth → Supabase Auth → JWT Token → API Authorization Header
```

---

## Recent Changes

### 2025-12-02: Redis & Chunking Implementation

**New Features:**
- Chunked audio upload for long recordings (30-second chunks)
- Redis job queue for background transcription
- Multi-provider support (openai, google, uplift, gemini)
- Background worker for async job processing

**New Files:**
- `app/services/redis_service.py` - Redis client & queue operations
- `app/services/chunk_service.py` - Chunked upload logic
- `app/workers/redis_worker.py` - Background job processor
- `app/workers/tasks/transcription.py` - Transcription task handler
- `scripts/start_worker.py` - Worker startup script

**Database Changes:**
- Added `recording_chunks` table
- Added session fields to `recordings` table

### 2025-12-01: Database Field Mapping Fix

Updated `storage_service.py` to match actual database schema:

| Code Field | Database Column |
|------------|-----------------|
| ~~`public_url`~~ | `file_url` |
| ~~`size`~~ | `file_size` |

### Repository Type Safety

Added `cast()` to repository methods to satisfy mypy type checking:

```python
# Before (mypy error)
return result.data

# After (type-safe)
return cast(Optional[Dict[str, Any]], result.data)
```

---

## Testing

```bash
# Run all tests
pytest .

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_repositories.py -v
```

Current status: **730+ tests passing**

---

## Running the Application

### Development (Local)

```bash
# Terminal 1: Start API server
uvicorn app.main:app --reload

# Terminal 2: Start background worker
python scripts/start_worker.py
```

### Development (Docker)

```bash
# Start all services (API + Redis)
docker-compose up

# Redis is automatically started in Docker
# No need for cloud Redis URL in development
```

### Environment Variables

```bash
# Required
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_KEY=your-service-key
OPENAI_API_KEY=sk-your-key

# Optional (for other providers)
GOOGLE_API_KEY=your-google-key
UPLIFTAI_KEY=your-uplift-key

# Redis (optional - defaults to localhost)
REDIS_URL=redis://localhost:6379/0
```
